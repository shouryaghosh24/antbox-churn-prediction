"""Point-in-time features and 90-day churn labels."""
import pandas as pd

from . import config
from .clean import net_sales

DAY = pd.Timedelta(days=1)
FEATURES = ["recency_days", "tenure_days", "n_orders", "spend_365", "spend_90", "orders_90",
            "avg_order_value", "mean_gap_days", "n_products", "n_cancels", "cancel_value",
            "is_repeat", "is_uk", "n_countries"]


def cutoffs(tx, n=config.N_CUTOFFS, horizon=config.HORIZON_DAYS):
    """Return non-overlapping cutoffs with a complete 365-day lookback, oldest first."""
    end = tx["invoice_date"].max().normalize() + DAY
    first = tx["invoice_date"].min().normalize()
    candidates = [end - (n - i) * horizon * DAY for i in range(n)]
    # A full annual lookback is required for comparable customer features.
    # Early cutoffs are excluded rather than silently treating partial history as a year.
    return [c for c in candidates if c - config.LOOKBACK_DAYS * DAY >= first]


def build_features(tx, alloc, cutoff, mode=config.LATE_CANCEL_MODE):
    start = cutoff - config.LOOKBACK_DAYS * DAY
    known = None if mode == "strict" else cutoff
    s = net_sales(tx, alloc, start, cutoff, cancels_known_before=known)
    g = s.groupby("customer_id")
    orders = s.groupby(["customer_id", "invoice"])["invoice_date"].min().reset_index()
    og = orders.groupby("customer_id")["invoice_date"]
    s90 = s[s["invoice_date"] >= cutoff - 90 * DAY].groupby("customer_id")

    f = pd.DataFrame(index=g.size().index)
    last, first = g["invoice_date"].max(), g["invoice_date"].min()
    f["recency_days"] = (cutoff - last).dt.total_seconds() / 86400
    f["tenure_days"] = (cutoff - first).dt.total_seconds() / 86400
    f["n_orders"] = og.size()
    f["spend_365"] = g["net_revenue"].sum()
    f["spend_90"] = s90["net_revenue"].sum()
    f["orders_90"] = s90["invoice"].nunique()
    f[["spend_90", "orders_90"]] = f[["spend_90", "orders_90"]].fillna(0)
    f["avg_order_value"] = f["spend_365"] / f["n_orders"]
    gap = (og.max() - og.min()).dt.total_seconds() / 86400 / (f["n_orders"] - 1)
    f["mean_gap_days"] = gap.where(f["n_orders"] > 1, config.LOOKBACK_DAYS)
    f["n_products"] = g["stock_code"].nunique()

    c = tx[tx["is_cancel"] & (tx["invoice_date"] >= start) & (tx["invoice_date"] < cutoff)]
    cg = c.groupby("customer_id")
    f["n_cancels"] = cg["invoice"].nunique().reindex(f.index, fill_value=0)
    f["cancel_value"] = (-cg["revenue"].sum()).reindex(f.index, fill_value=0)
    f["is_repeat"] = (f["n_orders"] > 1).astype(int)
    country = g["country"].last()
    f["is_uk"] = (country == "United Kingdom").astype(int)
    f["n_countries"] = g["country"].nunique().astype(float)
    # Slicing only (not a model input). Threshold uses pre-cutoff spend only.
    f["is_wholesale"] = (f["spend_365"] > f["spend_365"].quantile(config.WHOLESALE_QUANTILE)).astype(int)
    f.index.name = "customer_id"
    return f


def labels(tx, alloc, cutoff, customers):
    end = cutoff + config.HORIZON_DAYS * DAY
    buyers = net_sales(tx, alloc, cutoff, end, cancels_known_before=end)["customer_id"].unique()
    return pd.Series((~customers.isin(buyers)).astype(int), index=customers, name="churned")


def snapshot(tx, alloc, cutoff, mode=config.LATE_CANCEL_MODE):
    f = build_features(tx, alloc, cutoff, mode)
    f["churned"] = labels(tx, alloc, cutoff, f.index)
    f["cutoff"] = cutoff
    return f

"""Cleaning waterfall, cancellation matching and the one-row-per-customer table."""
import numpy as np
import pandas as pd

from . import config

# Five-digit stock codes, plus the small DCGS#### and SP#### product ranges.
PRODUCT_CODE = r"^(?:\d{5}[A-Z]*|DCGS\d{4}[A-Z]?|SP\d{4})$"


def clean(raw):
    """Return (transactions, waterfall). Each removed row gets exactly one reason."""
    df = raw.copy()
    df["revenue"] = df["quantity"] * df["price"]
    steps = [{"step": "raw input", "rows": len(df), "revenue": df["revenue"].sum()}]

    def drop(mask, reason):
        nonlocal df
        steps.append({"step": f"removed: {reason}", "rows": int(mask.sum()),
                      "revenue": df.loc[mask, "revenue"].sum()})
        df = df.loc[~mask]

    # The UCI workbook's two sheets overlap on 1-9 Dec 2010, so this is not cosmetic.
    drop(df.duplicated(subset=list(raw.columns)), "exact duplicate row")
    drop(~df["stock_code"].str.match(PRODUCT_CODE), "non-product code (postage, fees, manual)")
    drop(df["price"] <= 0, "zero or negative price (stock adjustment)")
    drop(df["quantity"] == 0, "zero quantity")
    drop(df["invoice"].str.startswith("C") & (df["quantity"] > 0), "cancel invoice with positive quantity")
    drop(df["customer_id"].isna(), "missing Customer ID")

    df = df.assign(customer_id=df["customer_id"].astype("int64"), is_cancel=df["quantity"] < 0)
    df = df.sort_values(["invoice_date", "is_cancel", "invoice", "stock_code", "quantity", "price"],
                        kind="mergesort").reset_index(drop=True)
    for label, m in [("kept: sales", ~df["is_cancel"]), ("kept: cancellations/returns", df["is_cancel"])]:
        steps.append({"step": label, "rows": int(m.sum()), "revenue": df.loc[m, "revenue"].sum()})

    waterfall = pd.DataFrame(steps)
    body = waterfall.iloc[1:]
    assert body["rows"].sum() == waterfall.iloc[0]["rows"], "row totals do not reconcile"
    assert np.isclose(body["revenue"].sum(), waterfall.iloc[0]["revenue"], rtol=0, atol=0.01), \
        "revenue does not reconcile"
    return df, waterfall


def match_cancellations(tx):
    """Allocate each cancelled unit to the most recent earlier sale of the same
    customer and product. Processed in time order, so adding future rows can never
    change an earlier allocation."""
    keys = tx.loc[tx["is_cancel"], ["customer_id", "stock_code"]].drop_duplicates()
    sub = tx.reset_index().merge(keys, on=["customer_id", "stock_code"])
    sub = sub.sort_values(["customer_id", "stock_code", "index"], kind="mergesort")
    alloc, stack, current = [], [], None
    cols = ["index", "customer_id", "stock_code", "quantity", "invoice_date", "is_cancel"]
    for idx, cust, code, qty, date, is_cancel in sub[cols].itertuples(index=False):
        if (cust, code) != current:
            current, stack = (cust, code), []
        if not is_cancel:
            stack.append([idx, qty])
            continue
        need = -qty
        while need > 0 and stack:
            take = min(need, stack[-1][1])
            alloc.append((stack[-1][0], idx, date, take))
            stack[-1][1] -= take
            need -= take
            if stack[-1][1] == 0:
                stack.pop()
    out = pd.DataFrame(alloc, columns=["sale_row", "cancel_row", "cancel_date", "qty"])
    return out.astype({"sale_row": "int64", "cancel_row": "int64",
                       "cancel_date": "datetime64[ns]", "qty": "int64"})


def net_sales(tx, alloc, start, end, cancels_known_before=None):
    """Sales lines in [start, end) with cancelled units removed.
    cancels_known_before=None removes every matched cancellation."""
    sales = tx[~tx["is_cancel"] & (tx["invoice_date"] >= start) & (tx["invoice_date"] < end)]
    a = alloc if cancels_known_before is None else alloc[alloc["cancel_date"] < cancels_known_before]
    cancelled = a.groupby("sale_row")["qty"].sum().reindex(sales.index, fill_value=0)
    qty = sales["quantity"] - cancelled
    out = sales.assign(net_qty=qty, net_revenue=qty * sales["price"])
    return out[out["net_qty"] > 0]


def customer_table(tx):
    g = tx.groupby("customer_id")
    sales = tx[~tx["is_cancel"]].groupby("customer_id")
    table = pd.DataFrame({
        "country": g["country"].last(),
        "n_countries": g["country"].nunique(),
        "first_seen": g["invoice_date"].min(),
        "last_seen": g["invoice_date"].max(),
        "n_orders": sales["invoice"].nunique(),
        "gross_sales": sales["revenue"].sum(),
        "cancelled_value": -tx[tx["is_cancel"]].groupby("customer_id")["revenue"].sum(),
        "net_revenue": g["revenue"].sum(),
    })
    table[["n_orders", "gross_sales", "cancelled_value"]] = \
        table[["n_orders", "gross_sales", "cancelled_value"]].fillna(0)
    table["n_orders"] = table["n_orders"].astype(int)
    table["is_repeat"] = table["n_orders"] > 1
    table["is_wholesale"] = table["net_revenue"] > table["net_revenue"].quantile(config.WHOLESALE_QUANTILE)
    assert np.isclose(table["net_revenue"].sum(), tx["revenue"].sum(), rtol=0, atol=0.01)
    return table.reset_index()

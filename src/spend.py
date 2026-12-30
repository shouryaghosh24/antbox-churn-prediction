"""Experimental conditional future-spend model; not a causal estimate of saved value."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from .clean import net_sales
from .features import FEATURES

SPEND_FEATURES = FEATURES


def future_spend(tx: pd.DataFrame, alloc: pd.DataFrame, cutoff: pd.Timestamp) -> pd.Series:
    """Net revenue in the 90 days after cutoff, keyed by customer."""
    end = cutoff + pd.Timedelta(days=90)
    sales = net_sales(tx, alloc, cutoff, end, cancels_known_before=end)
    return sales.groupby("customer_id")["net_revenue"].sum()


def training_rows(tx, alloc, snapshots):
    """Use only historical customers who remained active and had positive future spend."""
    xs, ys = [], []
    for snap in snapshots:
        target = future_spend(tx, alloc, pd.Timestamp(snap["cutoff"].iloc[0]))
        y = target.reindex(snap.index, fill_value=0.0)
        eligible = (snap["churned"] == 0) & (y > 0)
        if eligible.any():
            xs.append(snap.loc[eligible, SPEND_FEATURES])
            ys.append(y.loc[eligible])
    if not xs:
        raise ValueError("No positive-spend non-churner training rows are available.")
    return pd.concat(xs), pd.concat(ys)


def fit_spend_model(tx, alloc, snapshots):
    x, y = training_rows(tx, alloc, snapshots)
    model = HistGradientBoostingRegressor(max_depth=3, learning_rate=0.05, max_iter=200,
                                          min_samples_leaf=50, l2_regularization=1.0,
                                          early_stopping=False, random_state=42)
    model.fit(x, np.log1p(y.clip(lower=0)))
    return model


def evaluate_spend_model(model, tx, alloc, snapshot):
    """Evaluate only on non-churners; this is conditional spend, not churner counterfactual truth."""
    target = future_spend(tx, alloc, pd.Timestamp(snapshot["cutoff"].iloc[0]))
    y_all = target.reindex(snapshot.index, fill_value=0.0)
    mask = (snapshot["churned"] == 0) & (y_all > 0)
    if not mask.any():
        return {}, pd.Series(index=snapshot.index, dtype=float)
    pred = np.expm1(model.predict(snapshot[SPEND_FEATURES])).clip(0)
    y, p = y_all.loc[mask], pd.Series(pred, index=snapshot.index).loc[mask]
    metrics = {"n_positive_spend_non_churners": int(mask.sum()),
               "mae": float(mean_absolute_error(y, p)),
               "rmse": float(np.sqrt(mean_squared_error(y, p))),
               "wape": float(np.abs(y - p).sum() / max(y.sum(), 1e-9)),
               "r2": float(r2_score(y, p)) if len(y) > 1 else float("nan")}
    return metrics, pd.Series(pred, index=snapshot.index)

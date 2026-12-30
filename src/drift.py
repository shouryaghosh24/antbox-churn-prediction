"""Transparent population and target drift diagnostics for chronological snapshots."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .features import FEATURES


def _numeric_edges(reference: pd.Series, bins: int = 10) -> np.ndarray:
    x = pd.to_numeric(reference, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    if x.empty or x.nunique() <= 1:
        return np.array([-np.inf, np.inf])
    edges = np.unique(np.quantile(x, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:
        return np.array([-np.inf, np.inf])
    edges[0], edges[-1] = -np.inf, np.inf
    return edges


def psi(reference: pd.Series, current: pd.Series, bins: int = 10, epsilon: float = 1e-6) -> float:
    """Population Stability Index using reference-quantile bins."""
    edges = _numeric_edges(reference, bins)
    a = pd.to_numeric(reference, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    b = pd.to_numeric(current, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    if a.empty or b.empty:
        return float("nan")
    pa = np.histogram(a, bins=edges)[0].astype(float)
    pb = np.histogram(b, bins=edges)[0].astype(float)
    pa /= pa.sum()
    pb /= pb.sum()
    pa = np.clip(pa, epsilon, None)
    pb = np.clip(pb, epsilon, None)
    return float(np.sum((pb - pa) * np.log(pb / pa)))


def drift_table(snapshots: list[pd.DataFrame], cutoffs: list[pd.Timestamp]) -> pd.DataFrame:
    """Compare every later snapshot with the earliest complete-history snapshot."""
    if len(snapshots) != len(cutoffs) or len(snapshots) < 2:
        return pd.DataFrame(columns=["reference_cutoff", "cutoff", "feature", "metric", "value", "interpretation"])
    reference = snapshots[0]
    rows = []
    for snap, cutoff in zip(snapshots[1:], cutoffs[1:]):
        for feature in FEATURES:
            if feature not in reference or feature not in snap:
                continue
            value = psi(reference[feature], snap[feature])
            label = "not available" if not np.isfinite(value) else (
                "low" if value < 0.10 else "moderate" if value < 0.25 else "high")
            rows.append({"reference_cutoff": str(cutoffs[0].date()), "cutoff": str(cutoff.date()),
                         "feature": feature, "metric": "PSI", "value": value, "interpretation": label})
        rows.append({"reference_cutoff": str(cutoffs[0].date()), "cutoff": str(cutoff.date()),
                     "feature": "churn_rate", "metric": "absolute rate difference",
                     "value": float(snap["churned"].mean() - reference["churned"].mean()),
                     "interpretation": "percentage points (decimal scale)"})
    return pd.DataFrame(rows)

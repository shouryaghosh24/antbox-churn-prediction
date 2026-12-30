"""Recency baseline, one regularised model, out-of-time calibration."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from . import config
from .features import FEATURES


def signed_log(x):
    return np.sign(x) * np.log1p(np.abs(x))


def logistic(c):
    return make_pipeline(FunctionTransformer(signed_log), StandardScaler(),
                         LogisticRegression(C=c, max_iter=5000))


CANDIDATES = {
    "logistic C=0.01": lambda: logistic(0.01),
    "logistic C=0.1": lambda: logistic(0.1),
    "logistic C=1": lambda: logistic(1.0),
    "gradient boosting": lambda: HistGradientBoostingClassifier(
        max_depth=3, learning_rate=0.03, max_iter=200, min_samples_leaf=100,
        l2_regularization=1.0, early_stopping=False, random_state=config.SEED),
}


def fit(name, snaps):
    d = pd.concat(snaps)
    return CANDIDATES[name]().fit(d[FEATURES], d["churned"])


def fit_baseline(snaps):
    """Recency rule. One-variable logistic only turns days into a probability."""
    d = pd.concat(snaps)
    return logistic(1.0).fit(d[["recency_days"]], d["churned"])


def prob(model, snap, cols=FEATURES):
    return model.predict_proba(snap[cols])[:, 1]


def logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p)).reshape(-1, 1)


def fit_platt(p, y):
    cal = LogisticRegression(C=1e6).fit(logit(p), y)
    return lambda q: cal.predict_proba(logit(q))[:, 1]


def ece(y, p, bins=10):
    y, p = np.asarray(y), np.asarray(p)
    which = np.minimum((p * bins).astype(int), bins - 1)
    return float(sum(abs(y[which == b].mean() - p[which == b].mean()) * (which == b).mean()
                     for b in range(bins) if (which == b).any()))


def metrics(y, p):
    return {"base_rate": float(np.mean(y)), "pr_auc": float(average_precision_score(y, p)),
            "roc_auc": float(roc_auc_score(y, p)), "brier": float(brier_score_loss(y, p)),
            "ece": ece(y, p)}

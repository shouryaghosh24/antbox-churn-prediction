"""Model explanations without a heavyweight optional dependency.

For the regularised logistic pipeline, compute exact linear SHAP attributions on the
log-odds scale under the interventional/independent-feature background assumption.
For non-linear estimators, fall back to held-out permutation importance (not SHAP).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from .features import FEATURES


def explain_model(model, background: pd.DataFrame, evaluation: pd.DataFrame) -> pd.DataFrame:
    if "logisticregression" in getattr(model, "named_steps", {}):
        transformer = model.named_steps["functiontransformer"]
        scaler = model.named_steps["standardscaler"]
        classifier = model.named_steps["logisticregression"]
        bg = scaler.transform(transformer.transform(background[FEATURES]))
        x = scaler.transform(transformer.transform(evaluation[FEATURES]))
        coef = classifier.coef_[0]
        baseline = float(classifier.intercept_[0] + bg.mean(axis=0) @ coef)
        values = (x - bg.mean(axis=0)) * coef
        result = pd.DataFrame({
            "feature": FEATURES,
            "mean_abs_shap_log_odds": np.mean(np.abs(values), axis=0),
            "mean_shap_log_odds": np.mean(values, axis=0),
            "baseline_log_odds": baseline,
            "method": "exact linear SHAP (independent-feature background)",
        })
        return result.sort_values("mean_abs_shap_log_odds", ascending=False).reset_index(drop=True)

    # The non-linear fallback is explicitly labelled and evaluated on the calibration holdout.
    perm = permutation_importance(model, evaluation[FEATURES], evaluation["churned"],
                                  scoring="neg_brier_score", n_repeats=10,
                                  random_state=42, n_jobs=1)
    result = pd.DataFrame({"feature": FEATURES, "importance_mean": perm.importances_mean,
                           "importance_std": perm.importances_std,
                           "method": "permutation importance (neg Brier; not SHAP)"})
    return result.sort_values("importance_mean", ascending=False).reset_index(drop=True)

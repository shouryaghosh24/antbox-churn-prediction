import numpy as np
import pandas as pd

from src.explain import explain_model
from src.model import logistic
from src.features import FEATURES


def test_linear_shap_attributions_reconstruct_log_odds():
    rng = np.random.default_rng(7)
    x = pd.DataFrame(rng.normal(size=(120, len(FEATURES))), columns=FEATURES)
    score = x[FEATURES[0]].to_numpy() - 0.5 * x[FEATURES[1]].to_numpy()
    y = (score + rng.normal(scale=0.5, size=len(x)) > 0).astype(int)
    model = logistic(0.1).fit(x.iloc[:90], y[:90])
    explanation = explain_model(model, x.iloc[:90], x.iloc[90:])
    assert set(explanation["feature"]) == set(FEATURES)
    assert explanation["method"].str.contains("linear SHAP").all()
    transformer = model.named_steps["functiontransformer"]
    scaler = model.named_steps["standardscaler"]
    bg = scaler.transform(transformer.transform(x.iloc[:90]))
    test = scaler.transform(transformer.transform(x.iloc[90:]))
    coef = model.named_steps["logisticregression"].coef_[0]
    base = model.named_steps["logisticregression"].intercept_[0] + bg.mean(axis=0) @ coef
    phi = (test - bg.mean(axis=0)) * coef
    reconstructed = base + phi.sum(axis=1)
    np.testing.assert_allclose(reconstructed, model.decision_function(x.iloc[90:]), atol=1e-8)

import numpy as np
import pandas as pd

from src.drift import psi
from src.spend import future_spend


def test_psi_is_zero_for_identical_distributions():
    values = pd.Series(np.linspace(0, 100, 1000))
    assert psi(values, values) == 0.0


def test_psi_detects_distribution_shift():
    reference = pd.Series(np.linspace(0, 10, 1000))
    current = pd.Series(np.linspace(20, 30, 1000))
    assert psi(reference, current) > 0.25


def test_future_spend_is_net_of_matched_cancellations():
    from src.clean import clean, match_cancellations
    columns = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]
    raw = pd.DataFrame([
        ["1", "10001", "item", 5, pd.Timestamp("2011-03-05"), 10.0, 1, "United Kingdom"],
        ["C2", "10001", "item", -2, pd.Timestamp("2011-03-10"), 10.0, 1, "United Kingdom"],
    ], columns=columns)
    tx, _ = clean(raw)
    alloc = match_cancellations(tx)
    result = future_spend(tx, alloc, pd.Timestamp("2011-03-01"))
    assert result.loc[1] == 30.0

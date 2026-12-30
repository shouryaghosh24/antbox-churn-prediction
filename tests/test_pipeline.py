import pandas as pd
import pytest

from src.clean import clean, customer_table, match_cancellations
from src.features import build_features, cutoffs, labels
from src.leakage import (check_no_overlap, check_strict_only_removes, check_truncation, count_lowered)
from src.policy import evaluate, select

COLS = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]
CUT = pd.Timestamp("2011-03-01")


def row(invoice, qty, date, cust=1, code="10001", price=10.0):
    return [invoice, code, "x", qty, pd.Timestamp(date), price, cust, "United Kingdom"]


@pytest.fixture
def data():
    raw = pd.DataFrame([
        row("1", 5, "2011-01-10"),
        row("2", 3, "2011-02-20"),
        row("C3", -3, "2011-03-05"),            # cancels order 2 AFTER the cutoff
        row("4", 2, "2011-04-01"),
        row("5", 4, "2011-02-01", cust=2),
        row("5", 4, "2011-02-01", cust=2),      # duplicate
        row("6", 1, "2011-02-02", cust=None),
        row("7", 1, "2011-02-03", code="POST"),
    ], columns=COLS)
    tx, waterfall = clean(raw)
    return raw, tx, waterfall, match_cancellations(tx)


def test_totals_reconcile(data):
    raw, tx, waterfall, _ = data
    assert waterfall.iloc[1:]["rows"].sum() == len(raw)
    assert waterfall.iloc[1:]["revenue"].sum() == pytest.approx((raw.quantity * raw.price).sum())
    assert customer_table(tx)["net_revenue"].sum() == pytest.approx(tx["revenue"].sum())


def test_late_cancellation_rule(data):
    _, tx, _, alloc = data
    assert build_features(tx, alloc, CUT, "strict").loc[1, "spend_365"] == 50
    assert build_features(tx, alloc, CUT, "as_of").loc[1, "spend_365"] == 80


def test_no_leakage(data):
    _, tx, _, alloc = data
    check_truncation(tx, alloc, CUT)
    check_strict_only_removes(tx, alloc, CUT)


def test_future_purchase_changes_label_not_features(data):
    _, tx, _, alloc = data
    without = tx[tx["invoice"] != "4"].reset_index(drop=True)
    a2 = match_cancellations(without)
    pd.testing.assert_frame_equal(build_features(tx, alloc, CUT), build_features(without, a2, CUT))
    ids = build_features(tx, alloc, CUT).index
    assert labels(tx, alloc, CUT, ids)[1] == 0
    assert labels(without, a2, CUT, ids)[1] == 1


def test_windows_do_not_overlap(data):
    _, tx, _, _ = data
    check_no_overlap(cutoffs(tx), 90)
    with pytest.raises(AssertionError):
        check_no_overlap([CUT, CUT + pd.Timedelta(days=30)], 90)


def test_policy_c_respects_budget_and_positive_value():
    d = pd.DataFrame({"customer_id": [1, 2, 3], "p_churn": [0.9, 0.5, 0.99],
                      "spend_90": [1000.0, 2000.0, 0.0], "recency_days": [1, 2, 300], "churned": [1, 0, 1]})
    assert list(select(d, "C", 1000, 15, 0.3, 0.25)) == [1, 0]
    assert len(select(d, "C", 15, 15, 0.3, 0.25)) == 1
    assert evaluate(d, 15, 15, 0.3, 0.25)["A"]["net_profit"] == -15


def test_complete_history_cutoffs_exclude_partial_years():
    from src.features import cutoffs
    dates = pd.date_range("2009-12-01", "2011-12-09", freq="D")
    tx = pd.DataFrame({"invoice_date": dates})
    result = cutoffs(tx, n=6, horizon=90)
    assert len(result) == 4
    assert all(cutoff - pd.Timedelta(days=365) >= dates.min() for cutoff in result)


def test_cutoffs_returns_empty_when_no_full_lookback_exists():
    from src.features import cutoffs
    tx = pd.DataFrame({"invoice_date": pd.date_range("2011-01-01", periods=180, freq="D")})
    assert cutoffs(tx, n=6, horizon=30) == []


def test_multi_country_count_is_point_in_time(data):
    raw, _, _, _ = data
    extra = pd.DataFrame([row("8", 1, "2011-02-10", cust=1)], columns=COLS)
    extra.loc[:, "country"] = "France"
    tx, _ = clean(pd.concat([raw, extra], ignore_index=True))
    alloc = match_cancellations(tx)
    features = build_features(tx, alloc, CUT)
    assert features.loc[1, "n_countries"] == 2



def test_count_lowered_detects_customers_affected_by_late_cancellation(data):
    _, tx, _, alloc = data
    # Customer 1's February sale is cancelled after the cutoff, lowering strict spend.
    assert count_lowered(tx, alloc, CUT) == 1

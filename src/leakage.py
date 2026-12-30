"""The zero-leakage proof.

1. Delete every row dated on or after the cutoff, redo the cancellation matching, rebuild
   the features. They must be identical to the ones built from the full file.
   (Checked in "as_of" mode, where no later row is allowed to matter.)
2. "strict" mode may differ from "as_of" only by REMOVING pre-cutoff order lines that were
   cancelled later, as the brief requires. It can never add customers or spend.
3. Label windows of consecutive cutoffs do not overlap.
"""
import pandas as pd

from .clean import match_cancellations
from .features import build_features


def check_truncation(tx, alloc, cutoff):
    past = tx[tx["invoice_date"] < cutoff]
    full = build_features(tx, alloc, cutoff, mode="as_of")
    trunc = build_features(past, match_cancellations(past), cutoff, mode="as_of")
    pd.testing.assert_frame_equal(full, trunc)
    return len(full)


def check_strict_only_removes(tx, alloc, cutoff):
    a = build_features(tx, alloc, cutoff, mode="as_of")
    s = build_features(tx, alloc, cutoff, mode="strict")
    assert s.index.isin(a.index).all()
    assert (s["spend_365"] <= a.loc[s.index, "spend_365"] + 1e-6).all()
    return len(a) - len(s)


def check_no_overlap(cuts, horizon_days):
    for earlier, later in zip(cuts, cuts[1:]):
        assert earlier + pd.Timedelta(days=horizon_days) <= later, "label windows overlap"


def count_lowered(tx, alloc, cutoff):
    """Count customers whose strict-mode spend_365 is lower because of later cancellations.

    This is a diagnostic of the brief's strict cancellation rule, not a claim that
    the point-in-time feature pipeline itself leaks. The as_of snapshot is the
    point-in-time reference; strict mode removes pre-cutoff sales cancelled later.
    """
    as_of = build_features(tx, alloc, cutoff, mode="as_of")
    strict = build_features(tx, alloc, cutoff, mode="strict")
    common = strict.index.intersection(as_of.index)
    lowered = (as_of.loc[common, "spend_365"] - strict.loc[common, "spend_365"]) > 1e-6
    return int(lowered.sum())

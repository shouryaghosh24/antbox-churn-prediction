"""Every assumption in one place."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
ARTIFACTS = ROOT / "artifacts"
REPORTS = ROOT / "reports"
DATA_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"

HORIZON_DAYS = 90        # churn = no purchase in the next 90 days
LOOKBACK_DAYS = 365      # "active" = bought in the last 365 days (one full season)
N_CUTOFFS = 6            # the last one is the out-of-time test
WHOLESALE_QUANTILE = 0.99

# "strict": follow the brief - an order cancelled after the cutoff is not used in features.
# "as_of": use only what was known on the cutoff date (the order still looks valid).
LATE_CANCEL_MODE = "as_of"

COST = 15.0
MARGIN = 0.30
SAVE_RATE = 0.25
BUDGET_SHARE = 0.10
SEED = 42

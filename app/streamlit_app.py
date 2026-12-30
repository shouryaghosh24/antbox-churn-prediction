import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.policy import POLICIES, evaluate, expected_value, select  # noqa: E402

st.set_page_config(page_title="Who is worth saving?", layout="wide")


@st.cache_data
def load():
    d = pd.read_csv(ROOT / "artifacts" / "test_customers.csv")
    s = json.loads((ROOT / "artifacts" / "summary.json").read_text(encoding="utf-8"))
    return d, s


if not (ROOT / "artifacts" / "test_customers.csv").exists():
    st.error("No results yet. Run `python -m src.run` and commit the artifacts folder.")
    st.stop()

d, summary = load()
if summary.get("artifact_status") == "legacy_baseline_not_regenerated":
    st.warning("These are legacy baseline artifacts. Rerun `python -m src.run` with the raw UCI dataset before using this dashboard; the updated source has not yet regenerated these results.")
st.title("Who is worth saving?")
st.caption(f"Out-of-time test window: 90 days from {summary['test_cutoff']}. "
           f"{len(d):,} active customers. Model: {summary['model']}. "
           "Money is in the data's currency units, taken at face value. Profit is a scenario estimate, not causal ROI.")

with st.sidebar:
    budget = st.slider("Budget", 0, max(int(len(d) * 15), 5000), int(summary["default_budget"]), 15)
    cost = st.slider("Offer cost per customer", 1, 100, 15)
    margin = st.slider("Gross margin (%)", 5, 80, 30) / 100
    save = st.slider("Save rate (%)", 1, 80, 25) / 100

res = evaluate(d, budget, cost, margin, save)
for col, (k, v) in zip(st.columns(3), res.items()):
    col.metric(f"{k}. {POLICIES[k]}", f"{v['net_profit']:,.0f}")
    col.caption(f"ROI {v['roi']:.0%} · {v['targeted']:,} targeted · {v['churners_reached']:,} were real churners")

chart = pd.DataFrame({"policy": list(res), "net profit": [v["net_profit"] for v in res.values()]})
st.altair_chart(alt.Chart(chart).mark_bar().encode(
    x=alt.X("policy:N", axis=alt.Axis(labelAngle=0)), y="net profit:Q",
    tooltip=["policy", alt.Tooltip("net profit:Q", format=",.0f")]), width="stretch")

best = max(res, key=lambda k: res[k]["net_profit"])
if res[best]["net_profit"] <= 0:
    st.warning("At these settings no policy makes money: spend nothing.")

st.subheader("Look up a test customer")
cid = st.selectbox("Customer ID", d["customer_id"].sort_values().tolist())
row = d[d["customer_id"] == cid]
ev = float(expected_value(row, cost, margin, save).iloc[0])
target = row.index[0] in select(d, "C", budget, cost, margin, save)
a, b, c, e = st.columns(4)
a.metric("Chance of leaving", f"{row['p_churn'].iloc[0]:.0%}")
b.metric("Spend, last 90 days", f"{row['spend_90'].iloc[0]:,.0f}")
c.metric("Expected net value", f"{ev:,.2f}")
e.metric("Decision (policy C)", "Target" if target else "Skip")
if not target:
    st.caption("Skipped: expected value is not above zero." if ev <= 0 else
               "Skipped: worth targeting, but others rank higher and the budget ran out.")

with st.expander("Recommendation at the default settings"):
    st.write(summary["recommendation"])

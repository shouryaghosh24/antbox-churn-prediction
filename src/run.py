"""Rebuild every number:  python -m src.run"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve

from . import config, leakage
from .drift import drift_table
from .explain import explain_model
from .spend import fit_spend_model, evaluate_spend_model
from .clean import clean, customer_table, match_cancellations
from .data import load_raw
from .features import cutoffs, snapshot
from .model import CANDIDATES, fit, fit_baseline, fit_platt, metrics, prob
from .policy import POLICIES, contribution, evaluate, select

ECON = dict(cost=config.COST, margin=config.MARGIN, save_rate=config.SAVE_RATE)


def md(df, floatfmt="{:,.3f}"):
    def fmt(v):
        return floatfmt.format(v) if isinstance(v, (float, np.floating)) else str(v)
    rows = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    rows += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.astype(object).values]
    return "\n".join(rows)


def budget_for(df):
    return int(len(df) * config.BUDGET_SHARE) * config.COST


def scored(snap, p):
    d = snap.reset_index()[["customer_id", "recency_days", "spend_90", "churned",
                            "is_repeat", "is_uk", "is_wholesale", "n_countries"]]
    d["p_churn"] = p
    d["is_multi_country"] = (d["n_countries"] > 1).astype(int)
    return d


def walk_forward(snaps, cuts, name):
    """Every time window: train on all earlier cutoffs, predict the next one."""
    rows = []
    for i in range(1, len(cuts)):
        test = snaps[i]
        for label, p in [("recency baseline", prob(fit_baseline(snaps[:i]), test, ["recency_days"])),
                         (name, prob(fit(name, snaps[:i]), test))]:
            m = metrics(test["churned"], p)
            pol = evaluate(scored(test, p), budget_for(test), **ECON)
            rows.append({"cutoff": str(cuts[i].date()), "model": label, "customers": len(test), **m,
                         **{f"profit_{k}": v["net_profit"] for k, v in pol.items()}})
    return pd.DataFrame(rows)


def calibration_history(snaps, cuts, name):
    """Does Platt scaling help? Judged on windows BEFORE the test window."""
    rows = []
    for k in range(2, len(cuts) - 1):
        model = fit(name, snaps[:k - 1])
        platt = fit_platt(prob(model, snaps[k - 1]), snaps[k - 1]["churned"])
        p, y = prob(model, snaps[k]), snaps[k]["churned"]
        raw, cal = metrics(y, p), metrics(y, platt(p))
        rows.append({"evaluated_on": str(cuts[k].date()), "brier_before": raw["brier"],
                     "brier_after": cal["brier"], "ece_before": raw["ece"], "ece_after": cal["ece"]})
    return pd.DataFrame(rows)


def bootstrap(d, budget, n=2000):
    rng = np.random.default_rng(config.SEED)
    contrib = {k: contribution(d, select(d, k, budget, **ECON), **ECON) for k in POLICIES}
    draws = {k: [] for k in [*POLICIES, "C minus A", "C minus B"]}
    for _ in range(n):
        ix = rng.integers(0, len(d), len(d))
        s = {k: v[ix].sum() for k, v in contrib.items()}
        s["C minus A"], s["C minus B"] = s["C"] - s["A"], s["C"] - s["B"]
        for k, v in s.items():
            draws[k].append(v)
    return pd.DataFrame([{"policy": k, "low_95": float(np.percentile(v, 2.5)),
                          "high_95": float(np.percentile(v, 97.5))} for k, v in draws.items()])


def slices(d, budget):
    chosen = select(d, "C", budget, **ECON)
    d = d.assign(contrib=contribution(d, chosen, **ECON), hit=d.index.isin(chosen))
    rows = []
    for col, yes, no in [("is_wholesale", "wholesale (top 1%)", "retail"),
                         ("is_repeat", "repeat", "single order"), ("is_uk", "UK", "international"),
                         ("is_multi_country", "multi-country", "single-country")]:
        for val, label in [(1, yes), (0, no)]:
            s = d[d[col] == val]
            m = metrics(s["churned"], s["p_churn"]) if s["churned"].nunique() > 1 else {}
            rows.append({"slice": label, "customers": len(s), "churn_rate": float(s["churned"].mean()),
                         "roc_auc": m.get("roc_auc", float("nan")), "brier": m.get("brier", float("nan")),
                         "C_targeted": int(s["hit"].sum()), "C_profit": float(s["contrib"].sum())})
    return pd.DataFrame(rows)


def recommendation(pol, ci, d, budget):
    best = max(pol, key=lambda k: pol[k]["net_profit"])
    b = pol[best]
    if b["net_profit"] <= 0:
        return ("Do not run the campaign at these terms, because no policy made money on the test window. "
                "The cheapest correct action is to spend nothing. "
                "Revisit if the offer gets cheaper or the save rate is proven higher.")
    row = ci.set_index("policy").loc[best]
    contrib = contribution(d, select(d, best, budget, **ECON), **ECON)
    top10 = np.sort(contrib)[::-1][:10].sum()
    breakeven = config.SAVE_RATE * b["spent"] / (b["net_profit"] + b["spent"])
    return (f"Use policy {best}, {POLICIES[best]}: contact {b['targeted']:,} customers for "
            f"{b['spent']:,.0f}; the modelled net contribution is {b['net_profit']:,.0f} per quarter "
            f"(95% customer-bootstrap range {row['low_95']:,.0f} to {row['high_95']:,.0f}) under the "
            f"assumed {config.SAVE_RATE:.0%} save rate and {config.MARGIN:.0%} gross margin. "
            f"The break-even save rate is about {breakeven:.0%}. The 10 highest-contribution customers "
            f"supply {top10:,.0f} of the estimate. This is a scenario estimate, not causal campaign ROI: "
            "churn risk is not treatment uplift, and saved customers' counterfactual spend is unobserved. "
            "Run a randomised hold-out test before treating the estimate as realised profit.")


def main():
    config.ARTIFACTS.mkdir(exist_ok=True)
    config.REPORTS.mkdir(exist_ok=True)

    raw = load_raw()
    tx, waterfall = clean(raw)
    alloc = match_cancellations(tx)
    table = customer_table(tx)
    table.to_csv(config.ARTIFACTS / "customers.csv", index=False, float_format="%.2f")

    cuts = cutoffs(tx)
    leakage.check_no_overlap(cuts, config.HORIZON_DAYS)
    proof = pd.DataFrame([{"cutoff": str(c.date()),
                           "customers_identical_after_truncation": leakage.check_truncation(tx, alloc, c),
                           "customers_dropped_by_strict_rule": leakage.check_strict_only_removes(tx, alloc, c),
                           "customers_with_spend_lowered_by_later_cancels": leakage.count_lowered(tx, alloc, c)}
                          for c in cuts])
    snaps = [snapshot(tx, alloc, c) for c in cuts]

    if len(snaps) < 4:
        raise ValueError(
            f"Only {len(snaps)} cutoffs have a complete {config.LOOKBACK_DAYS}-day lookback. "
            "At least four are required for train/validation/calibration/test; do not reintroduce "
            "partial-history windows just to increase the fold count."
        )

    # Strict chronological protocol: train, select, calibrate, then one untouched test window.
    test, calib, valid = snaps[-1], snaps[-2], snaps[-3]
    selection = pd.DataFrame([{"model": n, **metrics(valid["churned"], prob(fit(n, snaps[:-3]), valid))}
                              for n in CANDIDATES])
    name = selection.sort_values("brier").iloc[0]["model"]
    model = fit(name, snaps[:-2])
    platt = fit_platt(prob(model, calib), calib["churned"])
    p_raw = prob(model, test)
    p_calibrated = platt(p_raw)
    p_base = prob(fit_baseline(snaps[:-1]), test, ["recency_days"])

    test_metrics = pd.DataFrame([
        {"model": "recency baseline", **metrics(test["churned"], p_base)},
        {"model": f"{name} (uncalibrated)", **metrics(test["churned"], p_raw)},
        {"model": f"{name} + Platt", **metrics(test["churned"], p_calibrated)}])

    history = calibration_history(snaps, cuts, name)
    # Calibration is enabled only when its earlier, pre-test walk-forward check improved Brier.
    use_calibration = bool(len(history) and history["brier_after"].mean() < history["brier_before"].mean())
    p = p_calibrated if use_calibration else p_raw
    profit_uncalibrated = evaluate(scored(test, p_raw), budget_for(test), **ECON)["C"]["net_profit"]
    no_recent_spend = float((test.loc[test["churned"] == 1, "spend_90"] == 0).mean())

    d = scored(test, p)
    drift = drift_table(snaps, cuts)
    explanations = explain_model(model, pd.concat(snaps[:-2]),
                                 test if "logisticregression" in getattr(model, "named_steps", {}) else calib)
    explanations.to_csv(config.ARTIFACTS / "feature_explanations.csv", index=False, float_format="%.6f")
    spend_metrics = {}
    spend_note = "Spend model not fitted."
    try:
        spend_model = fit_spend_model(tx, alloc, snaps[:-1])
        spend_metrics, spend_predictions = evaluate_spend_model(spend_model, tx, alloc, test)
        spend_predictions.rename("predicted_spend_if_active").to_csv(
            config.ARTIFACTS / "predicted_future_spend_test.csv", index_label="customer_id",
            float_format="%.2f")
        spend_note = (
            "Experimental gradient-boosted spend model trained only on earlier non-churners with "
            "positive future spend. Metrics are evaluated on positive-spend non-churners in the "
            "test horizon. Predictions are a conditional value proxy, not observed counterfactual "
            "spend for churners and are not used to claim campaign profit."
        )
    except ValueError as exc:
        spend_note = f"Spend model unavailable: {exc}"
    d.to_csv(config.ARTIFACTS / "test_customers.csv", index=False, float_format="%.6f")
    budget = budget_for(test)
    pol = evaluate(d, budget, **ECON)
    pol_table = pd.DataFrame([{"policy": f"{k}. {POLICIES[k]}", **v} for k, v in pol.items()])
    ci = bootstrap(d, budget)
    wf = walk_forward(snaps, cuts, name)
    sl = slices(d, budget)

    # Does the model beat an even simpler money rule? Rank by recent spend alone.
    rule = d.sort_values(["spend_90", "customer_id"], ascending=[False, True]).index[: int(budget // config.COST)]
    rule_profit = float(contribution(d, rule, **ECON).sum())

    modes = []
    for mode in ["strict", "as_of"]:
        s = [snapshot(tx, alloc, c, mode) for c in cuts]
        m = fit(name, s[:-2])
        q_raw = prob(m, s[-1])
        q_cal = fit_platt(prob(m, s[-2]), s[-2]["churned"])(q_raw)
        q = q_cal if use_calibration else q_raw
        e = evaluate(scored(s[-1], q), budget_for(s[-1]), **ECON)
        modes.append({"late_cancel_mode": mode, "customers": len(s[-1]), **metrics(s[-1]["churned"], q),
                      "profit_C": e["C"]["net_profit"]})

    fig, ax = plt.subplots(figsize=(6, 5))
    for label, q in [("recency baseline", p_base), ("model (raw)", p_raw),
                     ("model + Platt", p_calibrated)]:
        frac, mean = calibration_curve(test["churned"], q, n_bins=10, strategy="quantile")
        ax.plot(mean, frac, marker="o", label=label)
    ax.plot([0, 1], [0, 1], "k--", lw=1, label="perfect")
    ax.set(xlabel="predicted churn probability", ylabel="observed churn rate",
           title=f"Reliability on test window from {cuts[-1].date()}")
    ax.legend()
    fig.tight_layout()
    fig.savefig(config.REPORTS / "reliability.png", dpi=150)
    plt.close(fig)

    margins, saves = [0.2, 0.3, 0.4, 0.5], [0.05, 0.10, 0.15, 0.25, 0.35]
    grid = np.array([[evaluate(d, budget, config.COST, m, s)["C"]["net_profit"] for m in margins] for s in saves])
    fig, ax = plt.subplots(figsize=(6, 4.5))
    lim = max(np.abs(grid).max(), 1)
    ax.imshow(grid, cmap="RdBu", vmin=-lim, vmax=lim)
    ax.set_xticks(range(len(margins)), [f"{m:.0%}" for m in margins])
    ax.set_yticks(range(len(saves)), [f"{s:.0%}" for s in saves])
    for i in range(len(saves)):
        for j in range(len(margins)):
            ax.text(j, i, f"{grid[i, j]:,.0f}", ha="center", va="center", fontsize=9,
                    color="white" if abs(grid[i, j]) > 0.6 * lim else "black")
    ax.set(xlabel="gross margin", ylabel="save rate", title="Policy C net profit (0 = nobody worth targeting)")
    fig.tight_layout()
    fig.savefig(config.REPORTS / "breakeven_heatmap.png", dpi=150)
    plt.close(fig)

    rec = recommendation(pol, ci, d, budget)
    (config.REPORTS / "data_quality.md").write_text("\n\n".join([
        "# Data quality report",
        "Every row lands in exactly one line below; rows and revenue are asserted to add up to the raw input.",
        md(waterfall, "{:,.2f}"),
        f"- Net revenue after cleaning: {tx['revenue'].sum():,.2f}",
        f"- Cancelled units matched to an earlier sale: {int(alloc['qty'].sum()):,} of "
        f"{int(-tx.loc[tx['is_cancel'], 'quantity'].sum()):,} (the rest were sold before the data starts, "
        "or under another code or ID)",
        f"- Customers: {len(table):,}; wholesale (top 1% by net revenue): {int(table['is_wholesale'].sum())}, "
        f"holding {table.loc[table['is_wholesale'], 'net_revenue'].sum() / table['net_revenue'].sum():.0%} of revenue",
        f"- Customers seen in more than one country: {int((table['n_countries'] > 1).sum())} "
        "(latest country known at the cutoff is used)",
        "## Net revenue by month (seasonality)",
        md(tx.groupby(tx["invoice_date"].dt.strftime("%Y-%m"))["revenue"].sum().reset_index()
           .set_axis(["month", "net_revenue"], axis=1), "{:,.0f}"),
    ]) + "\n", encoding="utf-8")

    (config.REPORTS / "drift.md").write_text("\n\n".join([
        "# Temporal drift diagnostics",
        "Population Stability Index (PSI) compares each later complete-history snapshot with the first. "
        "As a common heuristic, below 0.10 is low, 0.10–0.25 moderate, and above 0.25 high. "
        "These are monitoring flags, not statistical significance tests.",
        md(drift, "{:,.4f}"),
        "The churn_rate row is an absolute rate difference on a decimal scale, not PSI.",
    ]) + "\n", encoding="utf-8")

    spend_report = "\n".join(f"- **{k}:** {v:,.4f}" if isinstance(v, (int, float, np.floating)) else f"- **{k}:** {v}"
                              for k, v in spend_metrics.items()) or "No spend-model metrics available."

    (config.REPORTS / "results.md").write_text("\n\n".join([
        "# Results",
        "## Recommendation", rec,
        "## Read this before trusting the numbers",
        f"- **Calibration decision:** {'Platt scaling enabled' if use_calibration else 'raw probabilities retained'} "
        "because the earlier walk-forward Brier comparison is the only evidence allowed to decide. "
        "The final test comparison is diagnostic and does not choose the method.",
        "\n".join([
            f"- **{no_recent_spend:.0%} of real churners spent nothing in their last 90 days.** With expected "
            "spend defined that way they are worth zero, so policy C never targets them, and A and B "
            "(which favour lapsed customers) lose nearly the whole budget.",
            f"- **Calibration transfer check:** test Brier was {test_metrics['brier'].iloc[1]:.3f} "
            f"uncalibrated versus {test_metrics['brier'].iloc[2]:.3f} with Platt. The calibrator was "
            f"fitted on a window with {calib['churned'].mean():.0%} churn; the test window had "
            f"{test['churned'].mean():.0%}. Policy C's modelled net contribution was "
            f"{profit_uncalibrated:,.0f} using raw probabilities and {pol['C']['net_profit']:,.0f} "
            "using the pre-test-selected probability strategy.",
            "- Earlier walk-forward calibration diagnostics:",
        ]),
        md(history),
        "## Zero-leakage proof", md(proof),
        "## Model selection (validation window only)", md(selection),
        f"Chosen on validation Brier score: **{name}**.",
        f"## Out-of-time test, cutoff {cuts[-1].date()}", md(test_metrics), "![reliability](reliability.png)",
        f"## Policies on the test window (budget {budget:,.0f})", md(pol_table, "{:,.2f}"),
        f"Sanity rule, not in the brief: target the top recent spenders and ignore churn: {rule_profit:,.0f}.",
        "## Bootstrap 95% intervals on profit", md(ci, "{:,.0f}"),
        "## Every time window (walk-forward, uncalibrated)", md(wf),
        "## Late cancellations: brief's rule vs point-in-time", md(pd.DataFrame(modes)),
        "## Slice audit (test window)", md(sl),
        "## Temporal drift", "See [drift diagnostics](drift.md).",
        "## Model explanations", md(explanations, "{:,.4f}"),
        "For logistic regression, the values are exact additive SHAP attributions on the log-odds scale "
        "under an independent-feature background assumption. For a non-linear selected model, the "
        "table is held-out permutation importance and is explicitly not labelled SHAP.",
        "## Experimental future-spend model", spend_note, spend_report,
        "This model is an additional value-estimation experiment; it does not establish causal "
        "retention uplift and is not substituted into the primary policy profit calculation.",
        "## Break-even", "![heatmap](breakeven_heatmap.png)",
    ]) + "\n", encoding="utf-8")

    (config.ARTIFACTS / "summary.json").write_text(json.dumps(
        {"test_cutoff": str(cuts[-1].date()), "model": name, "default_budget": budget,
         "calibration_enabled": use_calibration, "complete_history_cutoffs": [str(c.date()) for c in cuts],
         "spend_model_metrics": spend_metrics, "recommendation": rec}, indent=2), encoding="utf-8")
    print(open(config.REPORTS / "results.md", encoding="utf-8").read())


if __name__ == "__main__":
    main()

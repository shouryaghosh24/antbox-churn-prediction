"""The three targeting policies. Imported by both the pipeline and the app."""
import numpy as np

POLICIES = {"A": "Heuristic (days since last purchase)",
            "B": "Churn-only (predicted probability)",
            "C": "Expected value (only if above zero)"}


def expected_value(df, cost, margin, save_rate):
    return df["p_churn"] * save_rate * margin * df["spend_90"] - cost


def select(df, policy, budget, cost, margin, save_rate):
    """Indices of targeted customers. Ties break on customer_id so reruns match."""
    k = int(budget // cost) if cost > 0 else len(df)
    d = df.assign(ev=expected_value(df, cost, margin, save_rate))
    if policy == "C":
        d = d[d["ev"] > 0]
    key = {"A": "recency_days", "B": "p_churn", "C": "ev"}[policy]
    return d.sort_values([key, "customer_id"], ascending=[False, True], kind="mergesort").index[:k]


def contribution(df, chosen, cost, margin, save_rate):
    """Realised net profit per customer: the offer is paid for everyone targeted; margin
    is recovered (at the save rate) only from those who really did churn."""
    hit = df.index.isin(chosen)
    return np.where(hit, df["churned"] * save_rate * margin * df["spend_90"] - cost, 0.0)


def evaluate(df, budget, cost, margin, save_rate):
    out = {}
    for name in POLICIES:
        chosen = select(df, name, budget, cost, margin, save_rate)
        profit = float(contribution(df, chosen, cost, margin, save_rate).sum())
        spent = len(chosen) * cost
        out[name] = {"targeted": len(chosen), "spent": spent, "net_profit": profit,
                     "roi": profit / spent if spent else 0.0,
                     "churners_reached": int(df.loc[chosen, "churned"].sum())}
    return out

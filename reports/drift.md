# Temporal drift diagnostics

Population Stability Index (PSI) compares each later complete-history snapshot with the first. As a common heuristic, below 0.10 is low, 0.10–0.25 moderate, and above 0.25 high. These are monitoring flags, not statistical significance tests.

| reference_cutoff | cutoff | feature | metric | value | interpretation |
|---|---|---|---|---|---|
| 2010-12-15 | 2011-03-15 | recency_days | PSI | 0.4369 | high |
| 2010-12-15 | 2011-03-15 | tenure_days | PSI | 0.2982 | high |
| 2010-12-15 | 2011-03-15 | n_orders | PSI | 0.0030 | low |
| 2010-12-15 | 2011-03-15 | spend_365 | PSI | 0.0018 | low |
| 2010-12-15 | 2011-03-15 | spend_90 | PSI | 0.3802 | high |
| 2010-12-15 | 2011-03-15 | orders_90 | PSI | 0.4424 | high |
| 2010-12-15 | 2011-03-15 | avg_order_value | PSI | 0.0016 | low |
| 2010-12-15 | 2011-03-15 | mean_gap_days | PSI | 0.0010 | low |
| 2010-12-15 | 2011-03-15 | n_products | PSI | 0.0020 | low |
| 2010-12-15 | 2011-03-15 | n_cancels | PSI | 0.0002 | low |
| 2010-12-15 | 2011-03-15 | cancel_value | PSI | 0.0002 | low |
| 2010-12-15 | 2011-03-15 | is_repeat | PSI | 0.0000 | low |
| 2010-12-15 | 2011-03-15 | is_uk | PSI | 0.0000 | low |
| 2010-12-15 | 2011-03-15 | n_countries | PSI | 0.0000 | low |
| 2010-12-15 | 2011-03-15 | churn_rate | absolute rate difference | -0.0713 | percentage points (decimal scale) |
| 2010-12-15 | 2011-06-13 | recency_days | PSI | 0.2793 | high |
| 2010-12-15 | 2011-06-13 | tenure_days | PSI | 0.2966 | high |
| 2010-12-15 | 2011-06-13 | n_orders | PSI | 0.0037 | low |
| 2010-12-15 | 2011-06-13 | spend_365 | PSI | 0.0062 | low |
| 2010-12-15 | 2011-06-13 | spend_90 | PSI | 0.1905 | moderate |
| 2010-12-15 | 2011-06-13 | orders_90 | PSI | 0.2092 | moderate |
| 2010-12-15 | 2011-06-13 | avg_order_value | PSI | 0.0017 | low |
| 2010-12-15 | 2011-06-13 | mean_gap_days | PSI | 0.0005 | low |
| 2010-12-15 | 2011-06-13 | n_products | PSI | 0.0060 | low |
| 2010-12-15 | 2011-06-13 | n_cancels | PSI | 0.0026 | low |
| 2010-12-15 | 2011-06-13 | cancel_value | PSI | 0.0029 | low |
| 2010-12-15 | 2011-06-13 | is_repeat | PSI | 0.0000 | low |
| 2010-12-15 | 2011-06-13 | is_uk | PSI | 0.0000 | low |
| 2010-12-15 | 2011-06-13 | n_countries | PSI | 0.0000 | low |
| 2010-12-15 | 2011-06-13 | churn_rate | absolute rate difference | -0.0558 | percentage points (decimal scale) |
| 2010-12-15 | 2011-09-11 | recency_days | PSI | 0.3059 | high |
| 2010-12-15 | 2011-09-11 | tenure_days | PSI | 0.5027 | high |
| 2010-12-15 | 2011-09-11 | n_orders | PSI | 0.0055 | low |
| 2010-12-15 | 2011-09-11 | spend_365 | PSI | 0.0064 | low |
| 2010-12-15 | 2011-09-11 | spend_90 | PSI | 0.2252 | moderate |
| 2010-12-15 | 2011-09-11 | orders_90 | PSI | 0.2417 | moderate |
| 2010-12-15 | 2011-09-11 | avg_order_value | PSI | 0.0028 | low |
| 2010-12-15 | 2011-09-11 | mean_gap_days | PSI | 0.0040 | low |
| 2010-12-15 | 2011-09-11 | n_products | PSI | 0.0062 | low |
| 2010-12-15 | 2011-09-11 | n_cancels | PSI | 0.0041 | low |
| 2010-12-15 | 2011-09-11 | cancel_value | PSI | 0.0064 | low |
| 2010-12-15 | 2011-09-11 | is_repeat | PSI | 0.0000 | low |
| 2010-12-15 | 2011-09-11 | is_uk | PSI | 0.0000 | low |
| 2010-12-15 | 2011-09-11 | n_countries | PSI | 0.0000 | low |
| 2010-12-15 | 2011-09-11 | churn_rate | absolute rate difference | -0.2048 | percentage points (decimal scale) |

The churn_rate row is an absolute rate difference on a decimal scale, not PSI.

## Scope and limitations

This report evaluates temporal feature-distribution changes using Population Stability Index (PSI), comparing later complete-history snapshots with the initial reference snapshot.

KS statistics are not currently included in this implementation. The reported PSI thresholds are heuristic monitoring flags, not statistical significance tests. High PSI values indicate distribution changes that warrant investigation, but do not independently establish model degradation or its cause.

Churn-rate differences are reported separately from PSI and should not be interpreted as PSI values.

# Results

## Recommendation

Use policy C, Expected value (only if above zero): contact 429 customers for 6,435; the modelled net contribution is 4,528 per quarter (95% customer-bootstrap range 2,568 to 6,825) under the assumed 25% save rate and 30% gross margin. The break-even save rate is about 15%. The 10 highest-contribution customers supply 2,366 of the estimate. This is a scenario estimate, not causal campaign ROI: churn risk is not treatment uplift, and saved customers' counterfactual spend is unobserved. Run a randomised hold-out test before treating the estimate as realised profit.

## Read this before trusting the numbers

- **Calibration decision:** Platt scaling enabled because the earlier walk-forward Brier comparison is the only evidence allowed to decide. The final test comparison is diagnostic and does not choose the method.

- **72% of real churners spent nothing in their last 90 days.** With expected spend defined that way they are worth zero, so policy C never targets them, and A and B (which favour lapsed customers) lose nearly the whole budget.
- **Calibration transfer check:** test Brier was 0.229 uncalibrated versus 0.215 with Platt. The calibrator was fitted on a window with 64% churn; the test window had 49%. Policy C's modelled net contribution was 4,420 using raw probabilities and 4,528 using the pre-test-selected probability strategy.
- Earlier walk-forward calibration diagnostics:

| evaluated_on | brier_before | brier_after | ece_before | ece_after |
| ------------ | ------------ | ----------- | ---------- | --------- |
| 2011-06-13   | 0.176        | 0.168       | 0.089      | 0.026     |

## Point-in-time leakage validation and strict-mode diagnostic

The primary pipeline uses `as_of` mode. Customer features are constructed using only information available at each prediction cutoff. Future cancellations do not retroactively modify historical customer features.

The strict-mode figures below are retained as a sensitivity diagnostic to quantify the effect of the assignment's alternative cancellation rule. They are not used as the primary point-in-time results.

The truncation diagnostic checks that the `as_of` snapshot remains consistent when transactions after the cutoff are removed.

| cutoff     | customers_identical_after_truncation | customers_dropped_by_strict_rule | customers_with_spend_lowered_by_later_cancels |
| ---------- | ------------------------------------ | -------------------------------- | --------------------------------------------- |
| 2010-12-15 | 4196                                 | 1                                | 249                                           |
| 2011-03-15 | 4278                                 | 1                                | 227                                           |
| 2011-06-13 | 4312                                 | 0                                | 231                                           |
| 2011-09-11 | 4294                                 | 0                                | 199                                           |

## Model selection (validation window only)

| model             | base_rate | pr_auc | roc_auc | brier | ece   |
| ----------------- | --------- | ------ | ------- | ----- | ----- |
| logistic C=0.01   | 0.625     | 0.818  | 0.772   | 0.194 | 0.119 |
| logistic C=0.1    | 0.625     | 0.821  | 0.775   | 0.192 | 0.116 |
| logistic C=1      | 0.625     | 0.822  | 0.776   | 0.192 | 0.115 |
| gradient boosting | 0.625     | 0.824  | 0.777   | 0.190 | 0.110 |

Chosen on validation Brier score: **gradient boosting**.

## Out-of-time test, cutoff 2011-09-11

| model                            | base_rate | pr_auc | roc_auc | brier | ece   |
| -------------------------------- | --------- | ------ | ------- | ----- | ----- |
| recency baseline                 | 0.492     | 0.658  | 0.707   | 0.257 | 0.189 |
| gradient boosting (uncalibrated) | 0.492     | 0.718  | 0.767   | 0.229 | 0.182 |
| gradient boosting + Platt        | 0.492     | 0.718  | 0.767   | 0.215 | 0.141 |

![reliability](reliability.png)

## Policies on the test window (budget 6,435)

| policy                                  | targeted | spent    | net_profit | roi   | churners_reached |
| --------------------------------------- | -------- | -------- | ---------- | ----- | ---------------- |
| A. Heuristic (days since last purchase) | 429      | 6,435.00 | -6,435.00  | -1.00 | 309              |
| B. Churn-only (predicted probability)   | 429      | 6,435.00 | -6,408.18  | -1.00 | 331              |
| C. Expected value (only if above zero)  | 429      | 6,435.00 | 4,528.17   | 0.70  | 157              |

Sanity rule, not in the brief: target the top recent spenders and ignore churn: 753.

## Bootstrap 95% intervals on profit

| policy    | low_95 | high_95 |
| --------- | ------ | ------- |
| A         | -7,020 | -5,835  |
| B         | -6,981 | -5,832  |
| C         | 2,568  | 6,825   |
| C minus A | 8,945  | 13,380  |
| C minus B | 8,804  | 13,198  |

## Every time window (walk-forward, uncalibrated)

| cutoff     | model             | customers | base_rate | pr_auc | roc_auc | brier | ece   | profit_A   | profit_B   | profit_C  |
| ---------- | ----------------- | --------- | --------- | ------ | ------- | ----- | ----- | ---------- | ---------- | --------- |
| 2011-03-15 | recency baseline  | 4278      | 0.625     | 0.785  | 0.717   | 0.225 | 0.136 | -6,405.000 | -6,405.000 | 2,323.013 |
| 2011-03-15 | gradient boosting | 4278      | 0.625     | 0.824  | 0.777   | 0.190 | 0.110 | -6,405.000 | -6,405.000 | 4,213.821 |
| 2011-06-13 | recency baseline  | 4312      | 0.641     | 0.828  | 0.750   | 0.197 | 0.076 | -6,465.000 | -6,465.000 | 6,121.295 |
| 2011-06-13 | gradient boosting | 4312      | 0.641     | 0.852  | 0.801   | 0.167 | 0.040 | -6,465.000 | -6,425.336 | 9,479.785 |
| 2011-09-11 | recency baseline  | 4294      | 0.492     | 0.658  | 0.707   | 0.257 | 0.189 | -6,435.000 | -6,435.000 | 1,226.224 |
| 2011-09-11 | gradient boosting | 4294      | 0.492     | 0.713  | 0.767   | 0.225 | 0.172 | -6,435.000 | -6,435.000 | 4,372.108 |

## Late cancellations: brief's rule vs point-in-time

| late_cancel_mode | customers | base_rate | pr_auc | roc_auc | brier | ece   | profit_C  |
| ---------------- | --------- | --------- | ------ | ------- | ----- | ----- | --------- |
| strict           | 4294      | 0.492     | 0.718  | 0.767   | 0.216 | 0.142 | 4,570.561 |
| as_of            | 4294      | 0.492     | 0.718  | 0.767   | 0.215 | 0.141 | 4,528.169 |

## Slice audit (test window)

| slice              | customers | churn_rate | roc_auc | brier | C_targeted | C_profit  |
| ------------------ | --------- | ---------- | ------- | ----- | ---------- | --------- |
| wholesale (top 1%) | 43        | 0.047      | 1.000   | 0.013 | 24         | -360.000  |
| retail             | 4251      | 0.496      | 0.763   | 0.217 | 405        | 4,888.169 |
| repeat             | 2756      | 0.366      | 0.750   | 0.217 | 340        | 2,802.302 |
| single order       | 1538      | 0.717      | 0.599   | 0.212 | 89         | 1,725.867 |
| UK                 | 3911      | 0.494      | 0.764   | 0.217 | 355        | 3,152.671 |
| international      | 383       | 0.467      | 0.792   | 0.198 | 74         | 1,375.498 |
| multi-country      | 9         | 0.222      | 0.643   | 0.180 | 1          | -15.000   |
| single-country     | 4285      | 0.492      | 0.766   | 0.215 | 428        | 4,543.169 |

## Temporal drift

See [drift diagnostics](drift.md).

## Model explanations

| feature         | importance_mean | importance_std | method                                       |
| --------------- | --------------- | -------------- | -------------------------------------------- |
| n_orders        | 0.0202          | 0.0020         | permutation importance (neg Brier; not SHAP) |
| recency_days    | 0.0169          | 0.0009         | permutation importance (neg Brier; not SHAP) |
| spend_365       | 0.0065          | 0.0009         | permutation importance (neg Brier; not SHAP) |
| mean_gap_days   | 0.0031          | 0.0005         | permutation importance (neg Brier; not SHAP) |
| tenure_days     | 0.0019          | 0.0004         | permutation importance (neg Brier; not SHAP) |
| spend_90        | 0.0011          | 0.0001         | permutation importance (neg Brier; not SHAP) |
| orders_90       | 0.0003          | 0.0001         | permutation importance (neg Brier; not SHAP) |
| avg_order_value | 0.0002          | 0.0001         | permutation importance (neg Brier; not SHAP) |
| n_products      | 0.0002          | 0.0001         | permutation importance (neg Brier; not SHAP) |
| is_uk           | 0.0002          | 0.0001         | permutation importance (neg Brier; not SHAP) |
| n_countries     | 0.0000          | 0.0000         | permutation importance (neg Brier; not SHAP) |
| is_repeat       | 0.0000          | 0.0000         | permutation importance (neg Brier; not SHAP) |
| cancel_value    | -0.0001         | 0.0001         | permutation importance (neg Brier; not SHAP) |
| n_cancels       | -0.0002         | 0.0001         | permutation importance (neg Brier; not SHAP) |

For logistic regression, the values are exact additive SHAP attributions on the log-odds scale under an independent-feature background assumption. For a non-linear selected model, the table is held-out permutation importance and is explicitly not labelled SHAP.

## Experimental future-spend model

Experimental gradient-boosted spend model trained only on earlier non-churners with positive future spend. Metrics are evaluated on positive-spend non-churners in the test horizon. Predictions are a conditional value proxy, not observed counterfactual spend for churners and are not used to claim campaign profit.

- **n_positive_spend_non_churners:** 2,182.0000
- **mae:** 736.3604
- **rmse:** 3,930.3789
- **wape:** 0.5906
- **r2:** 0.3393

This model is an additional value-estimation experiment; it does not establish causal retention uplift and is not substituted into the primary policy profit calculation.

## Break-even

![heatmap](breakeven_heatmap.png)

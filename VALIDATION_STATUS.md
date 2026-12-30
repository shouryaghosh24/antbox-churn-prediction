# Validation status — real-data rerun completed

**Automated tests: 17 passed**

## Dataset used

- **File:** `data/raw/online_retail_II.csv`
- **Source:** UCI Online Retail II dataset.
- **Rows:** 1,067,371
- **Date range:** 2009-12-01 07:45:00 to 2011-12-09 12:50:00
- **Distinct non-null customer IDs:** 5,942
- **Missing Customer IDs:** 243,007 rows, handled by the cleaning pipeline and excluded from customer-level labelling.

The raw CSV was used for local validation but is excluded from Git tracking and is not included in the public GitHub repository. Generated artifacts are included so the deployed dashboard can run without the raw dataset.

## Verification performed

The following commands completed successfully against the real dataset:

```bash
python -m src.run
python -m pytest -q
```

**Automated tests: 17 passed.**

Full pipeline runtime in the validation environment was approximately 30 seconds.

The following outputs were regenerated:

- `artifacts/customers.csv`
- `artifacts/test_customers.csv`
- `artifacts/summary.json`
- `artifacts/feature_explanations.csv`
- `artifacts/predicted_future_spend_test.csv`
- `reports/results.md`
- `reports/data_quality.md`
- `reports/drift.md`
- `reports/reliability.png`
- `reports/breakeven_heatmap.png`

## Real-data headline results

Four complete-history cutoffs were retained:

- 2010-12-15
- 2011-03-15
- 2011-06-13
- 2011-09-11

Gradient Boosting was selected using validation Brier score (0.190 versus 0.192 for Logistic Regression with C=0.1).

On the untouched out-of-time test window:

| Metric                  | Result |
| ----------------------- | -----: |
| PR-AUC                  |  0.718 |
| ROC-AUC                 |  0.767 |
| Brier, uncalibrated     |  0.229 |
| Brier, Platt calibrated |  0.215 |
| ECE, Platt calibrated   |  0.141 |

The primary pipeline uses point-in-time `as_of` cancellation handling.

Under the assumed 25% save rate and 30% gross margin, Policy C produces a modelled net contribution of **4,528.17** for the test window.

The customer-bootstrap 95% interval is **2,568 to 6,825**.

These are retrospective scenario estimates, not causal campaign ROI. Churn propensity is not treatment uplift, and counterfactual saved spend is unobserved. The save rate remains an assumption requiring validation through a randomised hold-out experiment.

## Cancellation-mode sensitivity and leakage diagnostic

The primary configuration is:

```python
LATE_CANCEL_MODE = "as_of"
```

In `as_of` mode, customer features are constructed using information available at each prediction cutoff. Future cancellations do not retroactively modify historical customer features.

The strict-mode result is retained as a sensitivity comparison:

| Cancellation mode      | Policy C modelled net contribution |
| ---------------------- | ---------------------------------: |
| `as_of` — primary      |                           4,528.17 |
| `strict` — sensitivity |                           4,570.56 |

Strict-mode late cancellations lowered `spend_365` for the following numbers of customers:

| Cutoff     | Customers affected |
| ---------- | -----------------: |
| 2010-12-15 |                249 |
| 2011-03-15 |                227 |
| 2011-06-13 |                231 |
| 2011-09-11 |                199 |

This diagnostic quantifies the effect of the assignment's strict cancellation rule relative to the point-in-time `as_of` snapshot. The strict-mode figures are not the primary results. The diagnostic does not indicate that the `as_of` pipeline leaks future information.

## Methodological limitations

- Four valid temporal windows provide a limited evidence base; only one is held out as the final test window.
- Candidate cutoffs without a complete 365-day lookback are excluded.
- Calibration selection uses an earlier walk-forward comparison. The final test comparison is diagnostic only.
- Approximately 72% of observed churners spent zero in their last 90 days under the project's spend definition.
- The spend model is conditional on positive-spend non-churners. Predictions for churners are not observed counterfactual outcomes and are excluded from the primary profit estimate.
- PSI thresholds are monitoring heuristics, not statistical significance tests.
- Bootstrap intervals capture customer-resampling uncertainty, not model-selection, temporal or business-assumption uncertainty.
- Wholesale results are based on a small top-1% segment and should not be over-interpreted.
- The final test period includes the Christmas run-up. There is no explicit season feature and only one earlier Q4, so transfer to other quarters remains unverified.

The reports reflect the latest locally regenerated outputs from the real dataset. The raw dataset itself is not included in Git tracking.

Re-run the pipeline and automated tests after any code or data change.

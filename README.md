# AntBox — Customer Churn Prediction & Retention Intelligence

**An end-to-end machine learning system for identifying customers at risk of churn and prioritising retention interventions under a fixed business budget.**

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Deployed-FF4B4B)](https://streamlit.io/)
[![Tests](https://img.shields.io/badge/Tests-17%20Passed-success)](#validation-and-testing)
[![Model](https://img.shields.io/badge/Model-Gradient%20Boosting-orange)](#model-development)

**Live Application:** [Open AntBox Dashboard](https://antbox-churn-prediction-cff2y5mu8lgytrfdmqnhi2.streamlit.app/)

**GitHub Repository:** [shouryaghosh24/antbox-churn-prediction](https://github.com/shouryaghosh24/antbox-churn-prediction)

---

## 1. Project Overview

Customer churn prediction is useful only when predictions can support actionable business decisions.

This project develops a customer-level churn prediction and retention prioritisation system using the **UCI Online Retail II dataset**.

Rather than simply classifying customers as likely to churn, the system combines:

- Historical customer behaviour and transaction features.
- Gradient Boosting-based churn probability estimation.
- Probability calibration.
- Budget-constrained retention targeting.
- Expected-value-based campaign prioritisation.
- Experimental conditional future-spend modelling.

The final application allows users to explore retention strategies, adjust business assumptions and inspect individual customer recommendations.

### Business objective

Identify customers worth targeting for retention while operating within a predefined campaign budget.

The system compares three targeting strategies and recommends customers based on estimated economic contribution rather than churn probability alone.

## 2. Problem Formulation

The project formulates churn prediction as a temporal binary classification problem.

For each eligible customer at a prediction cutoff:

- Historical transactions are used to construct customer features.
- The next 90 days are used to determine the churn outcome.
- Customers with no qualifying purchase during the future horizon are labelled as churners, subject to the project's customer eligibility and cleaning rules.

Feature construction uses a 365-day historical lookback.

This creates a temporal prediction setup in which the model estimates future churn risk using information available at the prediction date.

## 3. Dataset

**Source:** [UCI Online Retail II Dataset](https://archive.ics.uci.edu/dataset/502/online+retail+ii)

| Property | Value |
|---|---:|
| Original transaction rows | 1,067,371 |
| Date range | 2009-12-01 to 2011-12-09 |
| Distinct non-null Customer IDs | 5,942 |
| Missing Customer IDs | 243,007 |

The dataset contains transaction-level retail information, including invoice details, product descriptions, quantities, prices, timestamps and customer identifiers.

Rows without customer identifiers are handled by the cleaning pipeline and excluded from customer-level labelling.

**Dataset availability:** The raw CSV was used for local real-data validation but is excluded from Git tracking. It is not bundled in this GitHub repository. The project configuration retains the official UCI download URL.

## 4. System Architecture

The project follows a modular pipeline separating data preparation, feature engineering, modelling, calibration, business policy evaluation and application presentation.

```text
UCI Online Retail II Dataset
            |
            v
       Data Cleaning
            |
            v
   Temporal Data Preparation
            |
            v
  Customer Feature Engineering
            |
            v
       Model Training
            |
            v
   Probability Calibration
            |
            v
  Out-of-Time Churn Prediction
            |
            v
   Retention Policy Evaluation
            |
            v
    Customer Prioritisation
            |
            v
      Streamlit Dashboard

       Experimental Component
                |
                v
  Conditional Future-Spend Model
```

The conditional future-spend model is evaluated separately and is not used in the primary Policy C profit calculation.

### Main pipeline components

| Component | Responsibility |
|---|---|
| `clean.py` | Transaction cleaning and data preparation |
| `data.py` | Dataset loading and temporal data handling |
| `features.py` | Customer-level feature engineering |
| `model.py` | Model training and probability calibration |
| `leakage.py` | Temporal and cancellation-mode validation |
| `spend.py` | Conditional future-spend modelling |
| `policy.py` | Retention policy and expected-value calculations |
| `drift.py` | Feature and distribution drift analysis |
| `explain.py` | Feature-level explanations |
| `run.py` | End-to-end pipeline orchestration |
| `app/streamlit_app.py` | Interactive business dashboard |

## 5. Feature Engineering

Customer-level features are constructed from historical transaction behaviour.

The feature engineering process captures different aspects of customer activity, including:

- **Recency:** Time since the customer's most recent purchase.
- **Frequency:** Historical purchasing activity.
- **Monetary behaviour:** Transaction value and spending patterns.
- **Purchase history:** Behaviour over the historical lookback period.
- **Customer activity:** Measures of engagement and transaction consistency.

The purpose is to represent customer purchasing behaviour at each prediction cutoff without incorporating information from the future.

## 6. Model Development

Gradient Boosting was selected as the primary churn prediction model.

Model selection was performed using validation Brier score.

| Candidate model | Validation Brier score |
|---|---:|
| Gradient Boosting | 0.190 |
| Logistic Regression (C=0.1) | 0.192 |

Gradient Boosting achieved the lower validation Brier score and was selected for the final evaluation.

### Probability calibration

The model's probability estimates are calibrated using Platt scaling.

Calibration is important because the downstream retention policy uses predicted probabilities in expected-value calculations. A model that ranks customers well but produces poorly calibrated probabilities can lead to unreliable business decisions.

Calibration selection uses an earlier walk-forward comparison. The final test comparison is reported as an evaluation diagnostic rather than being used to select the calibration strategy.

### Model explanations

The project reports held-out permutation importance using negative Brier score as the evaluation metric.

These results are permutation importance, not SHAP values for the selected Gradient Boosting model.

The implementation also contains exact additive SHAP attributions for Logistic Regression under an independent-feature background assumption. These explanation approaches are reported separately rather than treated as interchangeable.

## 7. Temporal Validation and Leakage Control

Random train-test splitting can create misleading results in transaction-based prediction problems because historical and future observations may become mixed.

This project uses chronological evaluation with complete-history cutoffs.

The four retained cutoffs are:

- 2010-12-15
- 2011-03-15
- 2011-06-13
- 2011-09-11

The final out-of-time test cutoff is **2011-09-11**.

### Cancellation handling

The primary pipeline uses:

```python
LATE_CANCEL_MODE = "as_of"
```

In `as_of` mode, historical customer features reflect information available at the prediction cutoff. Future cancellations do not retroactively modify earlier customer features.

The alternative `strict` mode is retained as a sensitivity comparison, not as the primary feature-construction mode.

This distinction is important for maintaining point-in-time consistency.

## 8. Out-of-Time Evaluation Results

The following results are from the untouched out-of-time test window.

| Metric | Result |
|---|---:|
| PR-AUC | **0.718** |
| ROC-AUC | **0.767** |
| Brier score — uncalibrated | 0.229 |
| Brier score — Platt calibrated | **0.215** |
| ECE — Platt calibrated | **0.141** |

The results indicate useful churn discrimination, with improved probability quality after calibration.

## 9. Business Retention Policy

Predicting churn does not automatically identify which customers should receive a retention offer.

The project therefore evaluates retention strategies using business assumptions and customer-level expected contribution.

### Default business assumptions

| Parameter | Value |
|---|---:|
| Campaign budget | £6,435 |
| Offer cost per customer | £15 |
| Gross margin | 30% |
| Assumed save rate | 25% |

### Targeting policies

Three targeting policies are evaluated:

- **Policy A — Heuristic:** Ranks customers by days since their last purchase.
- **Policy B — Churn-only:** Ranks customers by predicted probability of leaving, without considering customer value.
- **Policy C — Expected value:** Ranks customers by estimated net contribution and targets only customers with positive expected value, subject to the available budget.

Policy C is the selected strategy under the evaluated assumptions.

### Primary business result

**Policy C — Selected strategy**

| Metric | Result |
|---|---:|
| Customers targeted | 429 |
| Campaign budget | £6,435 |
| Modelled net contribution | **£4,528.17** |
| Customer-bootstrap 95% interval | £2,568–£6,825 |
| Approximate break-even save rate | 15% |

The top 10 customers contribute approximately £2,366 of the estimated total contribution.

### Business recommendation

Select **Policy C (Expected Value)** under the evaluated assumptions, targeting 429 customers within the £6,435 budget. The estimated net contribution is **£4,528.17**, with a customer-bootstrap 95% interval of £2,568–£6,825. The biggest risk is that the assumed 25% save rate is not established causal uplift, so the strategy should be validated through a randomised hold-out experiment before the estimate is treated as realised profit.

These figures are retrospective scenario estimates, not realised campaign profit or causal campaign ROI.

Predicted churn risk is not equivalent to treatment uplift. The actual counterfactual spending of customers who might have been saved is unobserved. The assumed save rate must be validated through a randomised hold-out experiment before treating the estimate as realised business value.

### Experimental future-spend model

An additional gradient-boosted spend model was evaluated using earlier non-churners with positive future spend. It estimates conditional future spending for customers with observed positive spend.

This model is an experimental value-estimation component. It is not used in the primary Policy C profit calculation. Predictions for churners cannot establish their counterfactual spending if they had been retained, so they are not treated as observed retained-customer value.

The primary retention policy uses each customer's last-90-day spend as the expected-spend input, following the assignment's specified approach.

## 10. Cancellation Sensitivity Analysis

The two cancellation modes produce slightly different business estimates.

| Cancellation mode | Policy C contribution |
|---|---:|
| `as_of` — primary | £4,528.17 |
| `strict` — sensitivity | £4,570.56 |

Strict-mode late cancellations lowered `spend_365` for the following number of customers:

| Cutoff | Customers affected |
|---|---:|
| 2010-12-15 | 249 |
| 2011-03-15 | 227 |
| 2011-06-13 | 231 |
| 2011-09-11 | 199 |

This analysis quantifies the impact of the alternative cancellation rule. It is not evidence that the primary `as_of` pipeline leaks future information.

## 11. Drift and Distribution Monitoring

The project includes temporal feature-distribution monitoring using Population Stability Index (PSI).

The drift report compares feature distributions across temporal windows and highlights potential distribution changes.

PSI thresholds are heuristic monitoring flags, not statistical significance tests.

**Scope limitation:** KS statistics are not currently included in this implementation. Distribution changes identified by PSI do not independently establish model degradation or its cause.

Churn-rate differences are reported separately from PSI and should not be interpreted as PSI values.

## 12. Slice Analysis

The project includes segment-level analysis to examine differences in model and business behaviour across customer groups.

The analysis considers wholesale versus retail customers, single versus repeat customers, and UK versus international customers.

Wholesale results are based on a small top-1% segment and should not be over-interpreted.

## 13. Streamlit Application

The project includes an interactive Streamlit dashboard for exploring the retention strategy.

**[Launch the live AntBox application](https://antbox-churn-prediction-cff2y5mu8lgytrfdmqnhi2.streamlit.app/)**

Application capabilities include:

- Overview of the retention strategy.
- Business assumption inspection and adjustment.
- Comparison of targeting policies.
- Customer-level churn probability lookup.
- Individual customer value and recommendation inspection.
- Visualisation of modelled retention contribution.

The dashboard uses precomputed artifacts, allowing the application to run without requiring the raw transaction dataset at runtime.

## 14. Validation and Testing

The latest real-data pipeline execution completed successfully.

Commands used:

```bash
python -m src.run
python -m pytest -q
```

**Test result: 17 passed.**

The following generated artifacts and reports were regenerated:

```text
artifacts/
├── customers.csv
├── test_customers.csv
├── summary.json
├── feature_explanations.csv
└── predicted_future_spend_test.csv

reports/
├── results.md
├── data_quality.md
├── drift.md
├── reliability.png
└── breakeven_heatmap.png
```

The generated artifacts are included in the repository so that the Streamlit application can use them without requiring the raw transaction dataset at runtime.

## 15. Methodological Limitations

The project has several important limitations:

1. Four valid temporal windows provide a limited evidence base; only one is held out as the final test window.
2. Candidate cutoffs without a complete 365-day historical lookback are excluded.
3. Calibration selection uses an earlier walk-forward comparison. The final test comparison is diagnostic only.
4. Approximately 72% of observed churners spent zero in their last 90 days under the project's spend definition.
5. The experimental spend model is conditional on positive-spend non-churners. Predictions for churners are not observed counterfactual outcomes and are excluded from the primary profit estimate.
6. PSI thresholds are monitoring heuristics, not statistical significance tests.
7. KS statistics are not currently included in the drift implementation.
8. Bootstrap intervals capture customer-resampling uncertainty, not model-selection, temporal or business-assumption uncertainty.
9. Wholesale results are based on a small top-1% segment and should not be over-interpreted.
10. The final test period includes the Christmas run-up. There is no explicit season feature and only one earlier Q4, so transfer to other quarters remains unverified.
11. The retention contribution is assumption-driven and must not be interpreted as causal campaign ROI.

## 16. Project Structure

```text
antbox-churn-prediction/
│
├── app/
│   └── streamlit_app.py
│
├── artifacts/
│   ├── customers.csv
│   ├── test_customers.csv
│   ├── summary.json
│   ├── feature_explanations.csv
│   └── predicted_future_spend_test.csv
│
├── reports/
│   ├── results.md
│   ├── data_quality.md
│   ├── drift.md
│   ├── reliability.png
│   └── breakeven_heatmap.png
│
├── src/
│   ├── clean.py
│   ├── data.py
│   ├── features.py
│   ├── model.py
│   ├── leakage.py
│   ├── spend.py
│   ├── policy.py
│   ├── drift.py
│   ├── explain.py
│   └── run.py
│
├── tests/
│   ├── test_data.py
│   ├── test_drift_spend.py
│   ├── test_explain.py
│   └── test_pipeline.py
│
├── requirements.txt
├── VALIDATION_STATUS.md
└── README.md
```

## 17. Run Locally

### Prerequisites

- Python 3.12
- Git

### Clone the repository

```bash
git clone https://github.com/shouryaghosh24/antbox-churn-prediction.git
cd antbox-churn-prediction
```

### Create a virtual environment

Windows:

```cmd
python -m venv .venv
.venv\Scripts\activate
```

Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Launch the dashboard

```bash
python -m streamlit run app/streamlit_app.py
```

The application will be available locally at:

```text
http://localhost:8501
```

The raw dataset is not included in the repository. To reproduce the complete pipeline, obtain the UCI dataset and place the required CSV at the path expected by the project configuration before running the pipeline.

### Run tests

```bash
python -m pytest -q
```

To regenerate the pipeline outputs after supplying the dataset:

```bash
python -m src.run
```

Re-run the pipeline and automated tests after any code or data change.

---

## 18. Future Improvements

Potential next steps include:

- Validate the retention strategy using a randomised controlled experiment.
- Estimate treatment uplift instead of relying only on churn propensity.
- Expand temporal validation across additional historical periods.
- Add KS statistics to the existing PSI drift monitoring.
- Improve calibration monitoring under distribution shift.
- Evaluate additional models and more robust spend-estimation approaches.
- Introduce seasonality-aware features.
- Add monitoring for prediction and business-policy performance after deployment.

---

## Author

**Shourya Ghosh**

B.Tech — Computer Science and Engineering  
KIIT University

[GitHub](https://github.com/shouryaghosh24)

---

*This project demonstrates an end-to-end machine learning workflow connecting customer behaviour modelling, temporal validation, probability calibration and budget-constrained business decision-making.*

# Data Quality and Cleaning Reconciliation Report

## 1. Cleaning overview

The raw UCI Online Retail II dataset contains 1,067,371 transaction rows.

The cleaning pipeline applies a sequence of deterministic rules to identify and handle duplicate records, non-product transactions, invalid prices, zero quantities, cancellation records and transactions without customer identifiers.

Every input row is assigned to exactly one category in the reconciliation waterfall below. The pipeline asserts that the row counts and revenue values reconcile to the raw input.

## 2. Cleaning reconciliation

| Cleaning stage | Rows | Revenue (£) |
|---|---:|---:|
| Raw input | 1,067,371 | 19,287,250.57 |
| Removed: exact duplicate row | 34,335 | 431,716.87 |
| Removed: non-product code (postage, fees, manual) | 5,870 | -71,354.97 |
| Removed: zero or negative price (stock adjustment) | 5,956 | 0.00 |
| Removed: zero quantity | 0 | 0.00 |
| Removed: cancellation invoice with positive quantity | 0 | 0.00 |
| Removed: missing Customer ID | 227,045 | 2,568,259.38 |
| Kept: sales | 776,579 | 17,068,582.72 |
| Kept: cancellations and returns | 17,586 | -709,953.43 |

**Net revenue after cleaning: £16,358,629.29**

The retained sales and cancellation/return amounts reconcile to the reported net revenue.

## 3. Cancellation and return reconciliation

Cancelled units were matched against earlier sales where possible.

- Total cancelled units: 464,292
- Cancelled units matched to an earlier sale: 450,259
- Unmatched cancelled units: 14,033

The unmatched remainder may relate to sales before the dataset begins or transactions recorded under another product code or customer identifier.

This matching diagnostic helps quantify the relationship between cancellation records and earlier sales without assuming that every cancellation can be directly matched.

## 4. Customer and wholesale analysis

After cleaning and customer-level aggregation:

| Measure | Result |
|---|---:|
| Customers | 5,875 |
| Wholesale customers (top 1% by net revenue) | 59 |
| Revenue held by wholesale segment | 31% |
| Customers observed in more than one country | 12 |

For customers appearing in multiple countries, the latest known country at the relevant prediction cutoff is used.

The wholesale segment is highly concentrated, making it important to distinguish high-value wholesale behaviour from ordinary retail purchasing patterns during analysis.

## 5. Sequential cleaning interpretation

Cleaning rules are applied sequentially. Each removed row is assigned to the first applicable cleaning rule, preventing double-counting in the reconciliation waterfall.

The raw dataset contains **243,007 rows with missing Customer IDs** before earlier cleaning rules are applied.

The waterfall attributes **227,045 rows** to the missing-Customer-ID stage because earlier rules have already removed some rows, including duplicates and invalid transactions.

These counts describe different stages of the cleaning process and are not contradictory.

## 6. Monthly net revenue and seasonality

Monthly net revenue is retained to examine temporal variation and potential seasonal patterns.

| Month | Net revenue (£) |
|---|---:|
| 2009-12 | 658,582 |
| 2010-01 | 526,390 |
| 2010-02 | 485,910 |
| 2010-03 | 656,463 |
| 2010-04 | 575,169 |
| 2010-05 | 555,749 |
| 2010-06 | 602,545 |
| 2010-07 | 564,483 |
| 2010-08 | 582,258 |
| 2010-09 | 778,185 |
| 2010-10 | 986,339 |
| 2010-11 | 1,121,081 |
| 2010-12 | 547,894 |
| 2011-01 | 471,430 |
| 2011-02 | 434,018 |
| 2011-03 | 573,138 |
| 2011-04 | 421,128 |
| 2011-05 | 650,314 |
| 2011-06 | 640,629 |
| 2011-07 | 580,215 |
| 2011-08 | 612,605 |
| 2011-09 | 921,809 |
| 2011-10 | 961,042 |
| 2011-11 | 1,113,102 |
| 2011-12 | 338,152 |

The monthly figures show substantial variation across the observation period, including higher revenue in October and November in both observed years.

This supports treating seasonality as a relevant consideration in temporal validation. However, the available history is limited to two years, so broader seasonal generalisation remains uncertain.

## 7. Data quality conclusions

The cleaning pipeline produces a reconciled transaction dataset and a customer-level dataset suitable for downstream temporal modelling.

The main considerations carried into subsequent analysis are:

- Missing customer identifiers are excluded from customer-level labelling.
- Cancellation and return transactions are retained in the cleaned revenue calculation.
- Duplicate and non-product transactions are removed using deterministic rules.
- Wholesale concentration is explicitly identified because a small segment accounts for a substantial share of revenue.
- Customers observed across multiple countries are assigned their latest known country at each prediction cutoff.
- Monthly revenue variation is documented to support seasonality-aware interpretation.

The reconciliation assertions provide a reproducible check that the cleaning process accounts for the raw input rows and revenue.

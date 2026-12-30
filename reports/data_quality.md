# Data quality report

Every row lands in exactly one line below; rows and revenue are asserted to add up to the raw input.

| step | rows | revenue |
|---|---|---|
| raw input | 1067371 | 19,287,250.57 |
| removed: exact duplicate row | 34335 | 431,716.87 |
| removed: non-product code (postage, fees, manual) | 5870 | -71,354.97 |
| removed: zero or negative price (stock adjustment) | 5956 | 0.00 |
| removed: zero quantity | 0 | 0.00 |
| removed: cancel invoice with positive quantity | 0 | 0.00 |
| removed: missing Customer ID | 227045 | 2,568,259.38 |
| kept: sales | 776579 | 17,068,582.72 |
| kept: cancellations/returns | 17586 | -709,953.43 |

- Net revenue after cleaning: 16,358,629.29

- Cancelled units matched to an earlier sale: 450,259 of 464,292 (the rest were sold before the data starts, or under another code or ID)

- Customers: 5,875; wholesale (top 1% by net revenue): 59, holding 31% of revenue

- Customers seen in more than one country: 12 (latest country known at the cutoff is used)

## Net revenue by month (seasonality)

| month | net_revenue |
|---|---|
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

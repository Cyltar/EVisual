# Purchase data verification

The Python pipeline read 924,446 source rows, rejected 361,134 and excluded 252,850 outside the purchase scope. All 310,462 purchases matched the original purchase records by resource, source row, request date, dealership province, make, model and powertrain.

The SQL checks found no differences between the purchase records and the 9,450 groups in `izev.monthly`. Each year covers 12 months.

| Request year | Purchases |
| --- | ---: |
| 2022 | 48,592 |
| 2023 | 119,216 |
| 2024 | 142,654 |

## Power BI verification

The report author verified the refreshed Overview and Compare pages in Desktop, including monthly and annual totals, tooltips, filters, navigation and Reset. With all filters cleared, December 2024 has 16,110 purchases, including 12,478 battery electric and 3,632 plug-in hybrid vehicles.

The exported project and PBIX contain the same 47 visual definitions. Each page has four native buttons for navigation, Monthly, Annual and Reset.

The report author reopened the exported PBIP and refreshed it successfully from PostgreSQL. After publishing the PBIX to Power BI Service, the author confirmed that all eight buttons worked with single clicks in Reading view.

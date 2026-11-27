# `growth_extract.csv`

Built by `scripts/00_make_extract.py` from the released Wildcat Capital Clean CSVs in `../HW05/`. These are the same files the Assignment 6 script reads. Nothing in this file comes from Power BI.

**Grain:** one row per **year × client tier × region**: 5 years (2020–2024) × 3 tiers (HNW, Retail, UHNW) × 5 regions = **75 rows**.

**Region:** the region of the client's advisor (`dim_advisor[region]`), reached through the fact table's own `advisor_id`. That is the relationship the Power BI model uses (`fact_portfolio_snapshot[advisor_id]` and `fact_transactions[advisor_id]` → `dim_advisor`). The script checks that every fact row's `advisor_id` equals `dim_client[advisor_id]`, so this is the same as using the client's advisor: 0 rows differ in either fact table.

| Column | Kind | Meaning | Can you add it up? |
|---|---|---|---|
| `year` | key | calendar year from `dim_date` | — |
| `client_tier` | key | `dim_client[client_tier]` | — |
| `region` | key | `dim_advisor[region]` | — |
| `ending_aum` | **balance** | `SUM(aum)` on the December snapshot of the year (dated 1 December, the last snapshot of each year). Matches `[Ending AUM]` | Across tiers and regions **within one year**: yes. Across years: **no**. Each year is a separate snapshot, so adding them counts the same money five times |
| `ending_aum_ly` | **balance** | `ending_aum` of the same tier × region one year earlier. Matches `[Ending AUM LY]`. **Blank for 2020**, because there is no 2019 | Same as `ending_aum`: within a year only |
| `net_flows` | **flow** | Deposits − Withdrawals summed over the calendar year. Same definition as `[Net Flows]` | Yes, across tiers, regions **and** years |
| `market_change` | **flow** (a derived change over the year) | `ending_aum − ending_aum_ly − net_flows`. Matches `[Market Change]`. **Blank for 2020** | Yes, within a year and across years. Within a year it adds back to the firm figure because every term is additive across tiers and regions |

## How to read `market_change`

`market_change` is whatever part of the year's AUM change net new money does not explain. That covers investment performance, plus fees, dividends and other cash effects. Two properties of the data make it **not** pure market return in some years:

| Year | What happened | Effect on `market_change` |
|---|---|---|
| 2021 | 310 new clients arrived with $1.06bn of AUM at year end, but only $33.8M of deposits were recorded for them | Inflated: most new-client money lands here |
| 2022 | 343 new clients, $1.13bn of AUM, $52.3M of deposits | Inflated the same way |
| 2023 | 175 clients left with $400.4M of AUM at the end of 2022, but only $26.6M of withdrawals were recorded for them | Pushed down: departing AUM shows as negative "market" change |
| **2024** | **No new clients and no departures** | **Closest to true performance.** Fees and other cash effects are still included |

Compare `market_change` across years with care. For **2024**, the year the dashboard is about, the split is clean.

## Totals for 2024 (sum of the 15 rows)

| | Value |
|---|---:|
| `ending_aum` | $12,729,572,078.86 |
| `ending_aum_ly` | $10,644,971,737.00 |
| `net_flows` | $77,513,055.26 |
| `market_change` | $2,007,087,286.60 |

Ending AUM of $12.73bn matches `Ending AUM` for 2024 in the Assignment 6 reconciliation.

Values are written rounded to the cent. `market_change` is calculated before rounding, so recomputing it from the rounded columns can differ by up to $0.015.

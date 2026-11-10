# Part D: Claude session for `AUM-Weighted Alpha`

Workflow: **Draft → Test → Debug → Review** (Week 10). Claude drafted the measure from the prompt below; I tested it in Power BI and pandas, and the checks are in `claude/verification.md`.

**How the session was run.** The assignment names Claude Desktop. I ran the session instead as a **fresh Claude agent started from Claude Code**, with no access to this repo, my files or the earlier conversation, and told not to use any tools. It saw only the message below, which makes it equivalent to a new Claude Desktop chat. The Claude Code session that started it already knew my answer, so it did not draft the measure itself.

Prompt design:
- The prompt gives Claude the exported metadata (full version in `claude/model_metadata.md`) plus what the metadata cannot say: the grain of `fact_portfolio_snapshot`, that `aum` is a balance and `active_alpha_ytd` is year-to-date, and the exact business definition from the assignment.
- My own `AUM-Weighted Alpha` and `Alpha Signal` (which only classifies it) are **removed** from the measure list so Claude cannot copy the answer. The other 16 measures are left in so Claude can reuse their patterns.
- The prompt deliberately does **not** say in which order to apply "last snapshot" and "exclude suspects", or which date function to use. Those are the decisions being tested.
- To keep the message to a single block, the column and relationship lists are compacted (one line per table, one line per relationship). The names, data types, directions and cardinalities are the same as in the export.

---

## Prompt 1 (sent verbatim)

**Framing line sent before the message:**

> You are acting as a chat assistant answering a single message, as if in a fresh Claude Desktop chat. Do NOT use any tools: do not read, search or list files, and do not run commands. Answer only from the message below. Your final reply will be saved verbatim as the assistant's response in a student's DAX session log, so write it as a complete, self-contained answer addressed to the user.

**Message:**

````text
You are helping me write one DAX measure for a Power BI semantic model of a wealth-management firm (Wildcat Capital). Use only the tables, columns and measures listed below. Do not invent names.

## The measure I need: `AUM-Weighted Alpha`

Business definition: `active_alpha_ytd` weighted by `aum`, at the last snapshot in the current filter, excluding rows where `is_return_suspect = 1`.

It goes in the `_Measures` table, formatted as a percentage. It must give the right answer in three places on my report:
1. a card with no filters (the whole history, 2020–2024)
2. a table with one row per `dim_date[Year]`
3. a table with one row per `dim_client[client_tier]`, limited to 2024 by a visual-level filter on `dim_date[Year]`

## What the metadata below does not tell you

- **Grain of `fact_portfolio_snapshot`:** one row per client per month. `client_id` + `snapshot_date` is unique. `snapshot_date` is always the **1st of the month** (2020-01-01 to 2024-12-01). Clients who left the firm simply stop having rows, so some months have fewer clients than others.
- **`aum`** is a **balance** (semi-additive): it can be summed across clients on one date, never across dates.
- **`active_alpha_ytd`** is a **year-to-date** active return against the client's benchmark, stored as a decimal (0.02 = +2%). It accumulates from January and restarts every year, so December holds the full-year figure. It is a rate (non-additive): never sum it, and do not average it across rows unweighted.
- **`is_return_suspect`** is a whole number, 0 or 1. A value of 1 means the return calculation is unreliable for that row.
- **`dim_date`** is marked as the date table and has every calendar day from 2020-01-01 to 2024-12-31. All relationships are many-to-one and single-direction, from the facts to the dimensions.
- **Ignore** the hidden `DateTableTemplate_…` and `LocalDateTable_…` tables. They come from Power BI's Auto date/time setting.

## Please give me

1. The DAX for the measure.
2. An explanation of its filter context: which date it reads in each of the three report places above, and how the suspect exclusion interacts with the choice of "last snapshot".
3. A DAX query I can run in DAX query view to test it (by year, and by tier for 2024).
4. Any assumptions you made, and any case where you think the measure could return a misleading or blank value.

## Model metadata (exported with INFO.VIEW queries)

### Columns (INFO.VIEW.COLUMNS) — Table | Column | DataType | DAX formula | IsHidden

_Measures | Column | Integer | | false
DateTableTemplate_b50879b8-... | Date, Day, Quarter, QuarterNo, Month, MonthNo, Year (calculated) | | | true
dim_advisor | advisor_id Integer; certifications Text; aum_target_mm Integer; years_experience Integer; region Text; last_name Text; first_name Text | false
dim_benchmark | name Text; benchmark_id Integer; ticker_proxy Text; asset_class Text | false
dim_client | age Integer; last_name Text; first_name Text; client_id Integer; zip_code Text; risk_profile Text; client_tier Text; primary_account_type Text; initial_aum Number; client_since Date; advisor_id Integer; is_active True/False; state Text; city Text | false
dim_date | is_quarter_end Integer; date_id Integer; Date Date; Year Integer; Quarter Integer; Month Integer; month_name Text; week_of_year Integer; day_of_week Text; is_month_end Integer; is_year_end Integer; is_trading_day Integer | false
dim_security | ticker Text; security_id Integer; expense_ratio_bps Integer; is_etf True/False; benchmark_id Integer; sector Text; asset_class Text; name Text | false
fact_fees | aum_basis Number; fee_type Text; fee_date Date; fee_id Integer; client_id Integer; advisor_id Integer; amount Number; bps_charged Number | false
fact_portfolio_snapshot | Year Integer; benchmark_return_ytd Number; return_ytd Number; aum Number; Month Integer; active_alpha_ytd Number; snapshot_date Date; benchmark_id Integer; advisor_id Integer; client_id Integer; snapshot_id Integer; is_return_suspect Integer; account_type Text; cash_pct Number | false
fact_transactions | txn_id Integer; price Number; amount Number; is_post_departure_txn Integer; client_id Integer; shares Number; advisor_id Integer; security_id Integer; txn_date Date; txn_type Text | false
LocalDateTable_976ce71a-... | QuarterNo, Month, MonthNo, Year, Date, Day, Quarter | | | true

### Relationships (INFO.VIEW.RELATIONSHIPS) — all IsActive = true, CrossFilteringBehavior = OneDirection, Many-to-One, State = Ready

'fact_transactions'[advisor_id] *<-1 'dim_advisor'[advisor_id]
'fact_transactions'[client_id] *<-1 'dim_client'[client_id]
'fact_transactions'[security_id] *<-1 'dim_security'[security_id]
'fact_transactions'[txn_date] *<-1 'dim_date'[date]
'fact_portfolio_snapshot'[advisor_id] *<-1 'dim_advisor'[advisor_id]
'fact_portfolio_snapshot'[benchmark_id] *<-1 'dim_benchmark'[benchmark_id]
'fact_portfolio_snapshot'[client_id] *<-1 'dim_client'[client_id]
'fact_portfolio_snapshot'[snapshot_date] *<-1 'dim_date'[date]
'fact_fees'[advisor_id] *<-1 'dim_advisor'[advisor_id]
'fact_fees'[client_id] *<-1 'dim_client'[client_id]
'fact_fees'[fee_date] *<-1 'dim_date'[date]
'dim_client'[client_since] *<-1 'LocalDateTable_976ce71a-...'[Date]
'dim_security'[benchmark_id] *<-1 'dim_benchmark'[benchmark_id]

### Existing measures (INFO.VIEW.MEASURES) — all in _Measures, State = Valid

Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)

Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)

AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )

Total Fees = SUM ( fact_fees[amount] )

Net Flows =
CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
    - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )

Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )

Ending AUM LY = CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )

AUM YoY % = DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )

Ending AUM PM = CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )

AUM MoM % = DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )

Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)

Fee Yield (bps) = DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )

Organic Growth Rate = DIVIDE ( [Net Flows], [Ending AUM LY] )

Top 10 Client Share =
VAR LastSnapshot =
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
VAR Top10 =
    TOPN (
        10,
        VALUES ( dim_client[client_id] ),
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnapshot ),
        DESC
    )
VAR Top10AUM =
    SUMX ( Top10, CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastSnapshot ) )
RETURN
    DIVIDE ( Top10AUM, [Ending AUM] )

Ending Clients Display = FORMAT([Ending Clients], "#,##0")

Avg AUM per Client Display = FORMAT([Avg AUM per Client], "$#,##0")
````

---

## Response 1 (verbatim)

## 1. The measure

Create it in `_Measures` and set **Format = Percentage** with 2 decimals (format string `0.00%`).

```dax
AUM-Weighted Alpha =
VAR LastSnapshot =
    MAX ( fact_portfolio_snapshot[snapshot_date] )        -- last snapshot that exists in the current filter
VAR ReliableRows =
    FILTER (
        fact_portfolio_snapshot,
        fact_portfolio_snapshot[snapshot_date] = LastSnapshot
            && fact_portfolio_snapshot[is_return_suspect] <> 1
            && NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
            && NOT ISBLANK ( fact_portfolio_snapshot[aum] )
    )
VAR WeightedAlpha =
    SUMX ( ReliableRows, fact_portfolio_snapshot[active_alpha_ytd] * fact_portfolio_snapshot[aum] )
VAR WeightAUM =
    SUMX ( ReliableRows, fact_portfolio_snapshot[aum] )
RETURN
    DIVIDE ( WeightedAlpha, WeightAUM )
```

How it handles each column type:
- **`aum` (semi-additive).** It is only summed across clients on one date (`LastSnapshot`), never across dates.
- **`active_alpha_ytd` (non-additive rate).** It is never summed on its own. It only appears multiplied by its own row's `aum`, and that total is divided by the total weight: Σ(alpha × aum) / Σ(aum).
- **Numerator and denominator use the same rows.** A suspect row, or a row with a blank alpha, is removed from both. Otherwise its AUM would still count in the denominator and pull the result toward 0.

`MAX ( fact_portfolio_snapshot[snapshot_date] )` gives the same date as the `LASTNONBLANK ( dim_date[Date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )` pattern in `Ending AUM`. That is because every fact row has a date and the relationship filters only from dimension to fact. `MAX` is simpler and avoids iterating 1,827 calendar days. The date is the latest month that has at least one row for *any* client in the current filter. (`dim_date[Date]` and `dim_date[date]` refer to the same column; DAX names are case-insensitive.)

## 2. Filter context in each report place

| Report place | Filters reaching the fact table | `LastSnapshot` | What the number means |
|---|---|---|---|
| **Card, no filters** | none | **2024-12-01** | AUM-weighted full-year **2024** alpha of clients still at the firm in Dec 2024. It is *not* a 2020–2024 cumulative or average alpha. |
| **Table by `dim_date[Year]`** | `Year = y` → `dim_date` → fact | **y-12-01** for each year (2020-12-01 … 2024-12-01) | Full-year alpha for each year, since December holds the full-year YTD figure. The **Total** row has no Year filter, so it repeats the 2024 value. |
| **Table by `dim_client[client_tier]`, visual filter Year = 2024** | `client_tier = t` (dim_client → fact) **and** `Year = 2024` (dim_date → fact) | For each tier, the latest 2024 month that has a row for a client of that tier. In practice **2024-12-01** for every tier. | 2024 full-year alpha per tier. The Total row (all tiers, 2024) also uses 2024-12-01. It is the AUM-weighted blend of the tiers, not their simple average. |

**How the suspect exclusion interacts with the "last snapshot".** The order is deliberate:

1. **First, pick the date.** `LastSnapshot` is computed from *all* rows in context, before the suspect filter.
2. **Then drop suspect rows** at that date only.

This means a suspect flag can never move the measure to an earlier month. If it could, a year might quietly report, say, a September YTD figure as if it were the full year, and the measure would read a different date from `Ending AUM` in the same visual.

The cost of this order: suspect rows at the last date are dropped, not replaced with that client's previous month. So the weight (`WeightAUM`) can be smaller than `[Ending AUM]`. The gap equals the AUM of the suspect rows on that date.

**If you want the other reading** ("the last snapshot among *reliable* rows"), compute the date from non-suspect rows:
`VAR LastSnapshot = CALCULATE ( MAX ( fact_portfolio_snapshot[snapshot_date] ), fact_portfolio_snapshot[is_return_suspect] <> 1 )`.
I don't recommend it, for the reason above.

## 3. Test query for DAX query view

```dax
DEFINE
    MEASURE _Measures[_LastSnapshot] =
        MAX ( fact_portfolio_snapshot[snapshot_date] )
    MEASURE _Measures[_RowsAtLast] =
        VAR d = [_LastSnapshot]
        RETURN COUNTROWS ( FILTER ( fact_portfolio_snapshot, fact_portfolio_snapshot[snapshot_date] = d ) )
    MEASURE _Measures[_SuspectRowsAtLast] =
        VAR d = [_LastSnapshot]
        RETURN COUNTROWS ( FILTER ( fact_portfolio_snapshot,
                   fact_portfolio_snapshot[snapshot_date] = d && fact_portfolio_snapshot[is_return_suspect] = 1 ) ) + 0
    MEASURE _Measures[_WeightAUM] =
        VAR d = [_LastSnapshot]
        RETURN SUMX ( FILTER ( fact_portfolio_snapshot,
                   fact_portfolio_snapshot[snapshot_date] = d && fact_portfolio_snapshot[is_return_suspect] <> 1 ),
                   fact_portfolio_snapshot[aum] )
    MEASURE _Measures[_UnweightedAlpha] =      -- comparison only; NOT the answer
        VAR d = [_LastSnapshot]
        RETURN AVERAGEX ( FILTER ( fact_portfolio_snapshot,
                   fact_portfolio_snapshot[snapshot_date] = d && fact_portfolio_snapshot[is_return_suspect] <> 1 ),
                   fact_portfolio_snapshot[active_alpha_ytd] )

-- (1) Card: no filters
EVALUATE
ROW (
    "Last Snapshot", [_LastSnapshot],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Ending AUM", [Ending AUM],
    "Weight AUM (non-suspect)", [_WeightAUM]
)

-- (2) By year
EVALUATE
SUMMARIZECOLUMNS (
    dim_date[Year],
    "Last Snapshot", [_LastSnapshot],
    "Rows at Last", [_RowsAtLast],
    "Suspect Rows at Last", [_SuspectRowsAtLast],
    "Ending AUM", [Ending AUM],
    "Weight AUM (non-suspect)", [_WeightAUM],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Unweighted Alpha", [_UnweightedAlpha]
)
ORDER BY dim_date[Year]

-- (3) By client tier, 2024 only
EVALUATE
SUMMARIZECOLUMNS (
    dim_client[client_tier],
    TREATAS ( { 2024 }, dim_date[Year] ),
    "Last Snapshot", [_LastSnapshot],
    "Rows at Last", [_RowsAtLast],
    "Suspect Rows at Last", [_SuspectRowsAtLast],
    "Ending AUM", [Ending AUM],
    "Weight AUM (non-suspect)", [_WeightAUM],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Unweighted Alpha", [_UnweightedAlpha]
)
ORDER BY dim_client[client_tier]
```

What to check in the results:
- `Last Snapshot` should be 12/1 of each year in (2), and 2024-12-01 for every tier in (3).
- The card value in (1) should equal the 2024 row in (2).
- `Ending AUM − Weight AUM` should equal the AUM of the suspect rows on that date. It should be 0 wherever `Suspect Rows at Last` = 0.
- Weighted and unweighted alpha should differ, which shows the weighting is doing something.
- **Manual check:** take the 2024-12-01 non-suspect rows, compute Σ(alpha×aum)/Σ(aum) yourself (for example in Python or Excel), and compare.

## 4. Assumptions and misleading or blank cases

**Assumptions**
- "Last snapshot in the current filter" means the latest `snapshot_date` with any row in context. The suspect filter is applied after that date is chosen, so suspect rows are dropped, not replaced.
- The weight is the client's `aum` on that same snapshot date, not average AUM over the year.
- Rows with a blank `active_alpha_ytd` or `aum` are left out of both numerator and denominator. This is a defensive step.
- `is_return_suspect <> 1` keeps rows where the flag is 0 or blank, which matches "exclude rows where = 1" literally.

**Cases where the value could mislead**
1. **The card looks like "all history" but it isn't.** With no filters it shows 2024 full-year alpha. Label it something like "AUM-Weighted Alpha (latest YTD, Dec 2024)".
2. **The Total row of the Year table repeats 2024.** It is not a 5-year figure. Consider hiding totals on that visual.
3. **Partial periods.** If a slicer ends mid-year (say through June 2024), the measure returns YTD-through-June, which is correct but not a full year. If the selected range starts mid-year (say Mar–May 2023), the figure still includes January and February, because the column is year-to-date and not alpha for the selected period.
4. **Survivorship.** Clients who left during a year have no December row. Their alpha drops out of that year's figure entirely, which could flatter the result if poor performers tended to leave.
5. **Suspect rows reduce coverage silently.** If many large clients are flagged on the last date, the figure rests on a small slice of AUM. Show `Weight AUM ÷ Ending AUM` next to it as a coverage check.
6. **Current tier applied to history.** `dim_client[client_tier]` holds each client's current tier. Clients who changed tier during 2024 are shown under their current tier.
7. **Mismatched dates across rows.** If a tier (or any other row of a visual) has no rows in the selected period's final month, it is evaluated at its own last month. The rows of one visual could then be read at different dates. Check `Last Snapshot` in the test query.

**Cases where the value could be blank**
- No fact rows in context, for example a filter on dates outside 2020-01-01 to 2024-12-01.
- Every row on the last date is suspect or has a blank alpha. This is most likely when filtered to a single client. The measure returns blank rather than falling back to an earlier month.
- The total AUM of the reliable rows is zero. `DIVIDE` then returns blank. If AUM can be negative (for example overdrawn accounts), the weighting can also give odd results.

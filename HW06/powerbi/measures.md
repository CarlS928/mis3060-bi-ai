# HW6 Measures: Wildcat Capital AUM & Performance

## Part A — Measure library

All measures sit in the `_Measures` table of `powerbi/hw06.pbix`. Every value quoted below matches pandas in `reports/measure_reconciliation.csv`.

Each measure implements one of the three additivity patterns from HW5 Part C:

| Pattern | Use for | Rule |
|---|---|---|
| **SUM** (additive) | Flows: fees, deposits, withdrawals | Safe to add across any dimension, including time |
| **Last balance** (semi-additive) | Balances: `aum`, client counts | Add across clients at one date; across time, take the last date that has data (`LASTNONBLANK`, because snapshots fall on the 1st of the month) |
| **Recompute and weight** (non-additive) | Rates, ratios, returns | Never add or average the stored values; rebuild the ratio from additive parts, weighting by AUM where needed |

| # | Measure | Format | Pattern |
|---|---|---|---|
| – | Total Fees | Currency | SUM |
| – | Net Flows | Currency | SUM |
| 0 | AUM (naive SUM) | Currency | SUM, wrongly applied to a balance |
| 1 | Ending AUM | Currency | Last balance |
| 2 | Ending Clients | Whole number | Last balance |
| 3 | Avg AUM per Client | Currency | Recompute |
| 4 | Ending AUM LY / AUM YoY % | Currency / % | Last balance, shifted one year / Recompute |
| 5 | Ending AUM PM / AUM MoM % | Currency / % | Last balance, shifted one month / Recompute |
| 6 | Avg Monthly AUM | Currency | Recompute (average of balances) |
| 7 | Fee Yield (bps) | Decimal, 1 dp | Recompute, from two fact tables |
| 8 | Organic Growth Rate | % | Recompute |
| 9 | AUM-Weighted Alpha | % | Recompute and weight, at the last balance |
| 10 | Alpha Signal | Text | Recompute and weight (classifies measure 9) |
| 11 | Top 10 Client Share | % | Last balance, then recompute |

### Base measures

```DAX
Total Fees = SUM ( fact_fees[amount] )
```
**Pattern: SUM.** Fees are a flow, so each month's fees add to the year's. **Meaning:** what Wildcat billed in the period ($48.7 m in 2024).

```DAX
Net Flows =
CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
    - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )
```
**Pattern: SUM** (deposits minus withdrawals, both flows). **Meaning:** new money clients brought in, net of what they took out ($77.5 m in 2024).

### 0. AUM (naive SUM): WRONG on purpose, not on the report

```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```
**Pattern: SUM, wrongly applied to a balance.** The measure description in the model says "WRONG: sums a balance across months". **Meaning:** none. It adds the same dollars once per month, so a year shows about 12 months of balances ($135.5 bn for 2024 against a true $12.7 bn) and the grand total shows 60 ($566.7 bn). It is kept only to show the trap; pandas makes the same mistake with the same result.

### 1. Ending AUM

```DAX
Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```
**Pattern: last balance.** `LASTNONBLANK` finds the last date in the filter that has snapshot rows, and the balances are summed across clients on that date only. **Meaning:** how much Wildcat manages at the end of the period: $12.73 bn on 1 Dec 2024.

### 2. Ending Clients

```DAX
Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```
**Pattern: last balance.** A client count is a stock, not a flow, so it is counted on the last date. **Meaning:** how many client relationships are on the books at period end: 2,325 at the end of 2024, after 175 departures in 2022–2023.

### 3. Avg AUM per Client

```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```
**Pattern: recompute.** The ratio is rebuilt from two last-balance measures, never averaged across rows. **Meaning:** the typical relationship size: $5.48 m firm-wide in 2024, ranging from $383 k (Retail) to $39.5 m (UHNW).

### 4. Ending AUM LY and AUM YoY %

```DAX
Ending AUM LY =
CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )
```
**Pattern: last balance, shifted one year.** `LASTNONBLANK` runs inside the shifted dates, so 2024 reads the 1 Dec 2023 balance. **Meaning:** the starting point the year is measured from ($10.64 bn for 2024).

```DAX
AUM YoY % =
DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```
**Pattern: recompute.** **Meaning:** how much the book grew over the year for any reason, flows and markets combined: +19.6% in 2024, −7.0% in 2022. It is blank for 2020 because there is no 2019 to compare with (DIVIDE has no third argument, so it doesn't show a fake 0%).

### 5. Ending AUM PM and AUM MoM %

```DAX
Ending AUM PM =
CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )
```
**Pattern: last balance, shifted one month.** **Meaning:** last month's closing balance: $12.21 bn for November 2024.

```DAX
AUM MoM % =
DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```
**Pattern: recompute.** **Meaning:** month-on-month momentum in the book: +4.2% in December 2024.

### 6. Avg Monthly AUM

```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```
**Pattern: recompute (average of balances).** The sum of balances is divided by the number of snapshot dates. It averages the monthly totals, not individual client rows. **Meaning:** the average AUM Wildcat carried through the period ($11.29 bn in 2024). This is the right base for revenue, because fees are earned on the balance each month, not only on the year-end one.

### 7. Fee Yield (bps)

```DAX
Fee Yield (bps) =
DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )
```
**Pattern: recompute, from two fact tables.** Monthly fees ÷ monthly AUM, annualized (× 12) and expressed in basis points (× 10,000). Both fact tables are filtered through the shared `dim_date` and `dim_client`. **Meaning:** annual revenue per dollar managed: 43.2 bps in 2024, 82.8 bps for Retail and 36.1 bps for UHNW. Part C(b) explains why it sits below the billed rate.

### 8. Organic Growth Rate

```DAX
Organic Growth Rate =
DIVIDE ( [Net Flows], [Ending AUM LY] )
```
**Pattern: recompute.** A flow divided by the prior year's closing balance. **Meaning:** growth from client money alone, with markets excluded: 0.73% in 2024 against 19.6% total growth (see Part C(d)).

### 9. AUM-Weighted Alpha

```DAX
AUM-Weighted Alpha =
VAR LastSnapshot =
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
RETURN
    CALCULATE (
        DIVIDE (
            SUMX (
                fact_portfolio_snapshot,
                fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd]
            ),
            SUM ( fact_portfolio_snapshot[aum] )
        ),
        LastSnapshot,
        fact_portfolio_snapshot[is_return_suspect] = 0,
        NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] )
    )
```
**Pattern: recompute and weight, at the last balance.** Σ(aum × alpha) ÷ Σ aum, computed only on the last snapshot because alpha is year-to-date, and without suspect returns. The last date is found before the suspect filter is applied. **Meaning:** how much the dollars Wildcat manages beat or trailed their benchmarks: +1.45% in 2024, with a high of +2.85% in 2022 (Part C(c)).

### 10. Alpha Signal

```DAX
Alpha Signal =
VAR Alpha = [AUM-Weighted Alpha]
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( Alpha ), BLANK (),
        Alpha >= 0.02, "Outperforming",
        Alpha <= -0.02, "Lagging",
        "In line"
    )
```
**Pattern: recompute and weight.** It classifies measure 9 after that measure is computed in the current filter, so it inherits that measure's pattern. **Meaning:** a plain-language flag for a manager: 2024 is "In line" firm-wide, but Retail is "Outperforming" (+2.4%). It is blank when there is no alpha to judge.

### 11. Top 10 Client Share

```DAX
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
```
**Pattern: last balance, then recompute.** Clients are ranked by their balance on the same last date that `[Ending AUM]` uses. `VALUES ( dim_client[client_id] )` ranks only the clients in the current filter, so in a tier table it gives the top 10 of that tier. **Meaning:** how concentrated the book is: the 10 largest clients hold 6.2% of firm AUM and 8.1% of UHNW AUM, so losing a single big relationship would hurt UHNW most.

### Measures report page

`powerbi/hw06.pbix` is saved with the **Measures** page open. It has:
- **Cards:** Ending AUM, Ending Clients, Avg AUM per Client and Top 10 Client Share.
- **A table by `dim_date[year]`.**
- **A table by `dim_client[client_tier]`**, limited to 2024 by a visual-level filter.

`AUM (naive SUM)` is not on the page.

## Part C — Design questions

Every number below comes from `scripts/02_design_questions.py` (output: `reports/design_questions.csv`), which reads only the clean CSVs. The values that are also measures (Ending AUM, Fee Yield, Organic Growth Rate, AUM YoY %, AUM-Weighted Alpha) match Power BI in `reports/measure_reconciliation.csv`.

### (a) `Ending AUM` vs `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )`

| With no filters | Value |
|---|---:|
| `Ending AUM` | **$12,729,572,078.86** |
| `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )` | **$13,149,297,713.80** |
| Difference | **$419,725,634.94** |

**Why they differ.** `Ending AUM` finds one last date for the whole filter context, 1 Dec 2024, and adds the balances on that date. SUMX instead loops over all 2,500 clients and runs `[Ending AUM]` once per client. Context transition filters each run to one client, so `LASTNONBLANK` finds **that client's own** last snapshot.

For the 2,325 clients still in the book, that date is 1 Dec 2024 and the two methods agree. For the **175 clients who left** (13 last seen in December 2022 and 162 during 2023, matching the 175 `is_active = False` rows in `dim_client`), SUMX adds their final balance before they left. Those 175 balances total exactly $419,725,634.94, the whole difference.

**Verified in Power BI.** I ran this query in DAX query view, and it returned the same two values as pandas: $12,729,572,078.86 and $13,149,297,713.80.

```DAX
EVALUATE
ROW (
    "Ending AUM", [Ending AUM],
    "SUMX over clients", SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )
)
```

**Which answers "How much do we manage today?"** Plain `Ending AUM`: **$12.73 billion**. The SUMX version counts $420 million that walked out of the door in 2022–2023. It mixes balances from different dates, so it is not a balance at any point in time. This is the semi-additive rule from HW5: a balance can be summed across clients only **at the same date**.

### (b) Why 2024 `Fee Yield (bps)` is lower than ICE 9 `Effective Fee Rate (bps)`

| 2024 | Numerator | Denominator | bps |
|---|---|---|---:|
| `Fee Yield (bps)` | $48,714,005.93 fees × 12 × 10,000 | Σ snapshot `aum` = $135.46 bn | **43.15** |
| `Effective Fee Rate (bps)` | same fees × 12 × 10,000 | Σ `fact_fees[aum_basis]` = $128.39 bn | **45.53** |

The numerator is the same, so the gap must come from the denominator. Pandas shows the cause:
- Where a client-month has a fee row, `aum_basis` equals the snapshot `aum` exactly (the largest absolute difference is $0.00). The two denominators agree row by row.
- But of the 27,900 client-months in the 2024 snapshot, **1,684 have no fee row at all**. Those months carry **$7.07 bn, or 5.22% of 2024 AUM**.
- `Fee Yield` divides by all AUM, including the months nobody was billed, while `Effective Fee Rate` divides only by AUM that has a fee row. The ratio is 43.15 / 45.53 = 0.948 = 1 − 0.0522 exactly.

**The data limitation: `fact_fees` is not a complete billing record.** The gaps are scattered, not a policy:
- Every one of the 2,325 clients was billed in 2024, but 1,082 of them are missing between 1 and 5 months.
- The gaps hit every tier (5.1%–5.9% of tier AUM), every account type and every month.
- The gaps appear in every year, between 3.3% and 6.0% of AUM.

A real fee waiver would follow a rule (a tier, an account type, a promotion), so this looks like **missing fee records rather than unbilled assets**. The model cannot tell which. A second record of fees exists, the `Advisory Fee` rows in `fact_transactions`, but it does not settle the question:
- It totals $62.19 m for 2024 against $48.71 m in `fact_fees`.
- Only 397 of the 1,684 missing months have an advisory fee transaction.

**Consequence.** `Effective Fee Rate` describes the price charged on billed assets. `Fee Yield` describes revenue per dollar managed, so it understates revenue if those fee rows were lost. A manager should check fee completeness with operations before comparing either number to a pricing target.

### (c) Why `AUM-Weighted Alpha` is read at the last snapshot, and why suspects are excluded

**Last snapshot only.** `active_alpha_ytd` is **year-to-date**: each month restates the cumulative alpha since 1 January, and the count restarts every year. The December row already contains January through November.

Averaging the 12 snapshots of a year mixes a one-month figure with an eleven-month one and so on, which answers no question. In 2024 the AUM-weighted alpha climbs from −0.01% (January YTD) to **1.45% (December YTD)**. Weighting all 12 snapshots together gives **0.32%**, a number that measures no actual period. Reading only the last snapshot in the filter gives the full-year figure for a year, and the year-to-date figure for any partial filter.

**Excluding `is_return_suspect = 1`.** On 1 Dec 2024, 148 of 2,325 rows are flagged. Their alphas are not realistic:
- They range from −120.9% to **+7,133.8%**, with a median of +53.6%.
- Every non-suspect row lies between −49.8% and +49.5%.
- The flagged rows hold only $15.5 m, which is 0.12% of AUM.

These look like return-calculation errors (for example, a deposit counted as investment gain), not performance.

| 2024, last snapshot | Suspects excluded | Suspects included |
|---|---:|---:|
| **AUM-weighted** | **1.45%** (the measure) | 1.67% |
| Simple mean | 0.88% | 15.56% |

The suspects carry little AUM, so including them moves the weighted alpha by 0.22 points. That is still enough to push it 15% higher. In the simple mean they dominate: client 341's $72,529 account at +7,134% counts as much as the firm's largest account ($82.4 m), and the average jumps to 15.6%.

Weighting by AUM answers "how did the dollars we manage do?". Excluding suspects keeps known-bad returns from setting the Outperforming / In line / Lagging signal.

Smaller slices are more at risk, and the 2024 tier table shows it (`scripts/03_alpha_edge_cases.py`). **All 148 suspect rows on 1 Dec 2024 belong to Retail clients.** Including them would lift Retail's weighted alpha from 2.40% to 7.62%, more than three times the real figure. An unweighted mean without suspects would drop it to 0.53%, which would change Retail's signal from "Outperforming" to "In line".

The exclusion also has to run *after* the last date is found. Client 1796's last five snapshots (August to December 2024) are all flagged, so the correct measure is blank for that client. If suspects were removed first, the measure would silently fall back to July 2024 and report +37.5%, a seven-month YTD figure presented as the full year.

### (d) Organic Growth Rate by client tier, 2024

| 2024 | Net flows | Organic Growth Rate | AUM YoY % | Non-flow growth (YoY − organic) | Share of AUM change from flows | Share of firm AUM |
|---|---:|---:|---:|---:|---:|---:|
| Retail | $44.2 m | **9.87%** | 19.13% | 9.26 pts | 52% | 4.2% |
| HNW | $25.2 m | **1.18%** | 19.64% | 18.46 pts | 6% | 20.0% |
| UHNW | $8.1 m | **0.10%** | 19.59% | 19.49 pts | 0.5% | 75.8% |
| Firm | $77.5 m | 0.73% | 19.58% | 18.85 pts | 3.7% | 100% |

**Where growth comes from.** All three tiers grew AUM by about 19.5%, but for very different reasons:
- **UHNW**, three-quarters of the firm, grew almost entirely from something other than client money. Net flows explain 0.5% of its $1.58 bn increase, so the rest is market gains (and dividends, net of fees).
- **Retail** is the only tier where clients actively added money. Net deposits equal 9.9% of its starting balance and half of its growth.
- Firm-wide, only **3.7%** of the $2.08 bn AUM increase is net new money. Wildcat's 2024 growth is a rising market, not winning assets. If markets had been flat, AUM would have grown about 0.7%.

**What it does not tell you:**
- **Not client acquisition or loss.** No client joined in 2024 and none left after November 2023, so these flows are existing clients topping up or drawing down. Organic growth here says nothing about winning new relationships.
- **Not the size of the business in dollars.** Retail's 9.87% is $44 m, a rounding error next to UHNW's $1.57 bn of market gains. A high rate on a small base does not move the firm.
- **Not gross activity.** Retail's $44 m net comes from $245 m in and $201 m out. Heavy two-way movement can hide churn risk that a net figure smooths over.
- **Not what the "market" part is.** YoY − organic lumps together investment returns, dividends kept in the account, and fees deducted. It is a remainder, not a performance figure. AUM-Weighted Alpha is the performance measure.
- **Not tier migration.** `dim_client[client_tier]` holds each client's current tier and applies it to every year (Type 1). A client who moved from HNW to UHNW appears as UHNW in 2023 as well, so the model cannot show growth that came from clients moving up a tier.
- **Not profitability.** Growth in Retail AUM earns 82.8 bps while UHNW earns 36.1 bps (Fee Yield, 2024). A dollar of Retail growth is worth more than twice a dollar of UHNW growth, which the growth rate ignores.

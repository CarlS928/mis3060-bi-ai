# HW6 DAX Measures: copy and paste into `_Measures`

For each block below: right-click `_Measures` → **New measure**, paste the whole block, press Enter, then set the format in **Measure tools → Format**. Build them in this order, because later measures reference earlier ones.

| Format code | Use for |
|---|---|
| Currency, 2 decimals (`$#,0.00`) | AUM and fee amounts |
| Whole number (`#,0`) | Client counts |
| Percentage, 2 decimals (`0.00%`) | Growth rates, alpha, shares |
| Decimal, 1 decimal (`#,0.0`) | bps |

---

## Base measures (from the ICEs)

```DAX
Total Fees = SUM ( fact_fees[amount] )
```
Format: Currency

```DAX
Net Flows =
CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
    - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )
```
Format: Currency

---

## 0. AUM (naive SUM): wrong on purpose, never put it on the report

```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```
Format: Currency. Put it in a display folder or description such as "WRONG: sums a balance across months".

## 1. Ending AUM (last balance)

```DAX
Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```
Format: Currency

## 2. Ending Clients (last balance, distinct count)

```DAX
Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( COUNTROWS ( fact_portfolio_snapshot ) ) )
)
```
Format: Whole number

## 3. Avg AUM per Client (recompute)

```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```
Format: Currency

## 4. Ending AUM LY and AUM YoY %

```DAX
Ending AUM LY =
CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )
```
Format: Currency

```DAX
AUM YoY % =
DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```
Format: Percentage. There is no third argument to DIVIDE, so 2020 shows blank instead of a fake 0%.

## 5. Ending AUM PM and AUM MoM %

```DAX
Ending AUM PM =
CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )
```
Format: Currency

```DAX
AUM MoM % =
DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```
Format: Percentage

## 6. Avg Monthly AUM (average of balances)

```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```
Format: Currency

## 7. Fee Yield (bps) (recompute from two fact tables)

```DAX
Fee Yield (bps) =
DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )
```
Format: Decimal, 1 decimal

## 8. Organic Growth Rate (recompute)

```DAX
Organic Growth Rate =
DIVIDE ( [Net Flows], [Ending AUM LY] )
```
Format: Percentage

## 9. AUM-Weighted Alpha (recompute and weight, at the last snapshot)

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
Format: Percentage

- The last date is found **before** the suspect filter is applied, so the measure always reads the true last snapshot in the current filter.
- The `NOT ISBLANK` line keeps any row with a missing alpha out of the denominator. If no row has a blank alpha, it changes nothing.
- If `is_return_suspect` loaded as **True/False** instead of a whole number, change `= 0` to `= FALSE ()`.

## 10. Alpha Signal (text)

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
Format: none (text). `active_alpha_ytd` is stored as a decimal, so +2% = 0.02.

## 11. Top 10 Client Share (within the current filter)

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
Format: Percentage

- `VALUES ( dim_client[client_id] )` keeps the ranking inside the current filter (for example one tier). `ALL ( dim_client )` would rank the whole firm and can push the share above 100%.
- Clients are ranked by their balance **at the same last snapshot** that `[Ending AUM]` uses. That way a client who left earlier with a large balance cannot take a top-10 slot while adding $0.
- If two clients tie at 10th place, TOPN returns both. With balances recorded to the cent this is very unlikely.

---

## Quick check query (DAX query view)

```DAX
EVALUATE
SUMMARIZECOLUMNS (
    dim_date[year],
    "Ending AUM", [Ending AUM],
    "Ending Clients", [Ending Clients],
    "AUM YoY %", [AUM YoY %],
    "Avg Monthly AUM", [Avg Monthly AUM],
    "Fee Yield (bps)", [Fee Yield (bps)],
    "Organic Growth Rate", [Organic Growth Rate],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha],
    "Alpha Signal", [Alpha Signal],
    "Top 10 Client Share", [Top 10 Client Share],
    "AUM (naive SUM)", [AUM (naive SUM)]
)
ORDER BY dim_date[year]
```

Sanity checks:
- `AUM (naive SUM)` should be roughly 12× `Avg Monthly AUM` in full years.
- `Ending AUM` should be in the billions, not the hundreds of billions.
- `AUM YoY %` and `Organic Growth Rate` should be blank for 2020.

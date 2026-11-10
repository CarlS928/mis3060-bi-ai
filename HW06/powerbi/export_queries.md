# HW6 Part B: export query for `reports/powerbi_values.csv`

One query returns every slice Part B needs, already in the `measure, slice, value` shape. The slice labels (`All`, `year=2024`, `tier=HNW|year=2024`, `month=2024-12`) are the same ones `scripts/01_reconcile_measures.py` uses, so do not rename them.

Every value is turned into text with `& ""`. That keeps the raw number at full precision, ignores the measure's format string (no `$12.73bn`), and lets the text measure `Alpha Signal` sit in the same column.

## Steps

1. Open `hw06.pbix` and go to **DAX query view** (left sidebar, below Model view).
2. Paste the query below and click **Run**. You should get **91 rows**.
3. Click **Copy** above the results grid (or click in the grid, press Ctrl+A, then Ctrl+C).
4. Paste into a new file `reports/powerbi_values.csv` and save it. The copied text is tab-separated with headers like `[measure]`, and the script reads that as is.
5. Run `python scripts/01_reconcile_measures.py`.

## Query

```DAX
DEFINE
    VAR GrandTotal =
        SELECTCOLUMNS (
            {
                ( "AUM (naive SUM)", [AUM (naive SUM)] & "" ),
                ( "Total Fees", [Total Fees] & "" ),
                ( "Net Flows", [Net Flows] & "" ),
                ( "Ending AUM", [Ending AUM] & "" ),
                ( "Ending Clients", [Ending Clients] & "" ),
                ( "Avg AUM per Client", [Avg AUM per Client] & "" ),
                ( "Ending AUM LY", [Ending AUM LY] & "" ),
                ( "AUM YoY %", [AUM YoY %] & "" ),
                ( "Ending AUM PM", [Ending AUM PM] & "" ),
                ( "AUM MoM %", [AUM MoM %] & "" ),
                ( "Avg Monthly AUM", [Avg Monthly AUM] & "" ),
                ( "Fee Yield (bps)", [Fee Yield (bps)] & "" ),
                ( "Organic Growth Rate", [Organic Growth Rate] & "" ),
                ( "AUM-Weighted Alpha", [AUM-Weighted Alpha] & "" ),
                ( "Alpha Signal", [Alpha Signal] & "" ),
                ( "Top 10 Client Share", [Top 10 Client Share] & "" )
            },
            "measure", [Value1],
            "slice", "All",
            "value", [Value2]
        )
    VAR ByYear =
        SELECTCOLUMNS (
            GENERATE (
                VALUES ( dim_date[year] ),
                {
                    ( "AUM (naive SUM)", [AUM (naive SUM)] & "" ),
                    ( "Ending AUM", [Ending AUM] & "" ),
                    ( "Ending AUM LY", [Ending AUM LY] & "" ),
                    ( "AUM YoY %", [AUM YoY %] & "" ),
                    ( "Avg Monthly AUM", [Avg Monthly AUM] & "" ),
                    ( "Fee Yield (bps)", [Fee Yield (bps)] & "" ),
                    ( "Organic Growth Rate", [Organic Growth Rate] & "" ),
                    ( "AUM-Weighted Alpha", [AUM-Weighted Alpha] & "" ),
                    ( "Alpha Signal", [Alpha Signal] & "" )
                }
            ),
            "measure", [Value1],
            "slice", "year=" & dim_date[year],
            "value", [Value2]
        )
    VAR ByTier2024 =
        CALCULATETABLE (
            SELECTCOLUMNS (
                GENERATE (
                    VALUES ( dim_client[client_tier] ),
                    {
                        ( "Ending AUM", [Ending AUM] & "" ),
                        ( "Avg AUM per Client", [Avg AUM per Client] & "" ),
                        ( "Ending AUM LY", [Ending AUM LY] & "" ),
                        ( "AUM YoY %", [AUM YoY %] & "" ),
                        ( "Fee Yield (bps)", [Fee Yield (bps)] & "" ),
                        ( "Organic Growth Rate", [Organic Growth Rate] & "" ),
                        ( "AUM-Weighted Alpha", [AUM-Weighted Alpha] & "" ),
                        ( "Alpha Signal", [Alpha Signal] & "" ),
                        ( "Top 10 Client Share", [Top 10 Client Share] & "" )
                    }
                ),
                "measure", [Value1],
                "slice", "tier=" & dim_client[client_tier] & "|year=2024",
                "value", [Value2]
            ),
            dim_date[year] = 2024
        )
    VAR Dec2024 =
        CALCULATETABLE (
            SELECTCOLUMNS (
                {
                    ( "Ending AUM", [Ending AUM] & "" ),
                    ( "Ending AUM PM", [Ending AUM PM] & "" ),
                    ( "AUM MoM %", [AUM MoM %] & "" )
                },
                "measure", [Value1],
                "slice", "month=2024-12",
                "value", [Value2]
            ),
            dim_date[year] = 2024,
            dim_date[month] = 12
        )
EVALUATE
UNION ( GrandTotal, ByYear, ByTier2024, Dec2024 )
ORDER BY [slice], [measure]
```

## Check before you save

- **91 rows**: 16 grand total + 9 × 5 years + 9 × 3 tiers + 3 for December 2024.
- Blank `value` cells are expected for `year=2020` in `Ending AUM LY`, `AUM YoY %` and `Organic Growth Rate` (there is no 2019).
- Values should look like `12729572078.86`, not `$12.73bn`.
- If a measure name errors, it does not match the name in your `_Measures` table exactly; fix the spelling in the query.

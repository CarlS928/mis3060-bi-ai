# Part D: Verifying Claude's `AUM-Weighted Alpha`

**Verdict: Claude's measure is correct as written.** It ran on the first try, its test query ran unchanged, and it matches both pandas and my own measure on all 12 slices tested, including the edge case built to catch the most likely error. I changed nothing in the DAX.

Claude's measure is in the model as `AUM-Weighted Alpha (Claude)`, next to my own `AUM-Weighted Alpha`. The prompt and full response are in `claude/dax_session.md`. The Power BI results of Claude's test query are saved in `reports/claude_alpha_test.csv`, and the pandas twins in `reports/alpha_edge_cases.csv` (from `scripts/03_alpha_edge_cases.py`).

## 1. Did it run as written? What did the test query return?

Both ran unchanged. The only edit was the name: I added `(Claude)` so it would not replace my measure, and changed the three `[AUM-Weighted Alpha]` references in the test query to match. Claude's test query returned:

| Slice | Last snapshot | Rows / suspect | Ending AUM | Weight AUM (non-suspect) | Claude's alpha | Unweighted |
|---|---|---|---:|---:|---:|---:|
| No filter (card) | 2024-12-01 | – | $12,729,572,078.86 | $12,714,028,572.76 | **1.4480%** | – |
| 2020 | 2020-12-01 | 1,847 / 91 | $8,130,190,789.37 | $8,120,077,423.96 | **−0.6802%** | −1.0139% |
| 2021 | 2021-12-01 | 2,157 / 84 | $10,010,301,949.11 | $10,003,159,502.72 | **−0.1574%** | −0.6339% |
| 2022 | 2022-12-01 | 2,500 / 79 | $9,308,159,286.53 | $9,302,568,019.09 | **2.8494%** | 2.6681% |
| 2023 | 2023-12-01 | 2,325 / 157 | $10,644,971,737.00 | $10,627,010,218.78 | **1.7689%** | 1.2056% |
| 2024 | 2024-12-01 | 2,325 / 148 | $12,729,572,078.86 | $12,714,028,572.76 | **1.4480%** | 0.8788% |
| HNW, 2024 | 2024-12-01 | 687 / 0 | $2,548,521,154.33 | $2,548,521,154.33 | **1.3988%** | 1.3482% |
| Retail, 2024 | 2024-12-01 | 1,394 / 148 | $533,452,497.89 | $517,908,991.79 | **2.4041%** | 0.5267% |
| UHNW, 2024 | 2024-12-01 | 244 / 0 | $9,647,598,426.64 | $9,647,598,426.64 | **1.4097%** | 1.3551% |

Every column matches pandas: the dates, row counts and suspect counts exactly, the AUM figures within $0.00001, and the alpha with a difference of 0.

## 2. Which rows of `measure_reconciliation.csv` prove it

The 9 `AUM-Weighted Alpha` rows: `All`, `year=2020` to `year=2024`, and `tier=HNW|year=2024`, `tier=Retail|year=2024`, `tier=UHNW|year=2024`. In each, my measure matches pandas, and Claude's value above matches my measure to within 1e-16. The `Alpha Signal` rows for the same slices follow from these: 2022 and Retail 2024 are "Outperforming" and the rest are "In line".

## 3. Edge cases

I chose each case because a plausible wrong version of the measure gives a **different** number there. Each wrong version was computed in pandas (`reports/alpha_edge_cases.csv`):

| Edge case | Why it is a trap | Wrong versions would show | Claude | Pass |
|---|---|---|---:|:-:|
| **Grand total (card)** | Without a date filter, a measure that ignores "last snapshot" reads all 60 months | Averaging all months: 0.38% · including suspects: 1.67% | 1.45% | ✅ |
| **`dim_date[Year]` = 2022** | The only "Outperforming" year, so an error here would flip the signal | All months: 1.06% · with suspects: 3.07% · unweighted: 2.67% | 2.85% | ✅ |
| **Retail, 2024 tier table** | All 148 suspect rows on 1 Dec 2024 are Retail, so this is where the exclusion matters most | With suspects: **7.62%** · unweighted: 0.53% ("In line") | 2.40% | ✅ |
| **Total row of the year table** | Claude said it repeats 2024 instead of giving a 5-year figure | – | 1.45% = 2024 | ✅ |

**Client-level and partial-period cases.** These come from a side-by-side comparison query in DAX query view that evaluates both measures on 12 slices; the results are in `reports/alpha_comparison.csv`. My measure and Claude's are identical on all 12 rows:

| Edge case | Why it is a trap | Wrong versions would show | Pandas | Claude | Pass |
|---|---|---|---:|---:|:-:|
| **Client 1796** (every snapshot from Aug to Dec 2024 flagged suspect) | If suspects are removed *before* the last date is found, the measure silently falls back to July 2024 and passes off that month's YTD figure as the full year | 37.54% | blank | **blank** | ✅ |
| **Client 2121** (left in Dec 2022, $43.4 m) | A measure tied to the model's overall last date, not the last date in the filter, returns blank for anyone who left | blank | 0.0006% | 0.0006% | ✅ |
| **June 2024 only** | A partial year: the measure should return YTD-through-June | with suspects: 0.16% | 0.027% | 0.027% | ✅ |

Client 1796 is the decisive test. It is the only slice where the order of "find last date" and "drop suspects" changes the answer, and Claude's measure returns blank there, as the definition requires. It also confirms Claude's own warning in its response: when every row on the last date is suspect, the measure *"returns blank rather than falling back to an earlier month"*.

## 4. What I changed, and why

**Nothing in the measure.** Claude's version and mine take different routes:

| | Mine | Claude's |
|---|---|---|
| Last date | `LASTNONBLANK ( dim_date[date], … )` used as a CALCULATE filter | `MAX ( fact_portfolio_snapshot[snapshot_date] )` in a variable |
| Suspect and blank exclusion | CALCULATE filter arguments | `FILTER` over the fact table, then two `SUMX` |

Both make the two decisions that matter in the same way:
1. The last date is found **before** suspect rows are removed.
2. Numerator and denominator use the same rows.

So they return identical results. I kept my own measure on the report page, since its date logic matches `Ending AUM` and `Top 10 Client Share`. Claude's measure stays in the model as tested evidence.

**Review notes on Claude's output.** Neither affects a result:
- **Test query inconsistency.** In the test query, `_WeightAUM` drops suspect rows but not blank-alpha rows, so it does not use exactly the same rows as the measure. It makes no difference here, because no `active_alpha_ytd` value is blank (checked in pandas).
- **Efficiency.** `FILTER ( fact_portfolio_snapshot, … )` scans the full 129,547-row fact table in every cell, where CALCULATE filter arguments would let the engine filter the column directly. That is fine at this size, but slower on a large model.
- **`<> 1` instead of `= 0`.** This would keep rows with a blank flag. The column has no blanks, so the two are equivalent here.

## 5. A claim I confirmed

**Claude's claim:** *"`Ending AUM − Weight AUM` should equal the AUM of the suspect rows on that date. It should be 0 wherever `Suspect Rows at Last` = 0."*

**Confirmed in Power BI and pandas.**
- For 2024, Power BI gives $12,729,572,078.86 − $12,714,028,572.76 = **$15,543,506.10**. Pandas gives exactly that for the AUM of the 148 suspect rows on 1 Dec 2024.
- For HNW and UHNW, which have 0 suspect rows, the gap is $0.00.
- For Retail, the gap is $15,543,506.10, the whole firm's suspect AUM, because every suspect row is a Retail row.

This also measures how much the exclusion costs: 0.12% of AUM is left out of the weight firm-wide, and 2.9% of Retail AUM.

**A second claim confirmed:** `MAX ( snapshot_date )` returns the same date as the `LASTNONBLANK` pattern in `Ending AUM`. The `Last Snapshot` column matches pandas' last date in all 9 slices, and Claude's `Ending AUM` column, which uses `LASTNONBLANK`, reads the same rows: 1,847 to 2,500 rows per date.

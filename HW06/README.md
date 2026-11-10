# HW6: DAX Measure Library — AUM & Performance

MIS3060 Business Intelligence with AI · Carl Soderman

This folder holds a library of DAX measures on the Wildcat Capital star schema, and proves each one with an independent pandas calculation:

| Part | Result | Where |
|---|---|---|
| **A** Measure library | 11 measures (plus base measures and the naive SUM trap), each formatted and documented with its additivity pattern; **Measures** report page | `powerbi/hw06.pbix`, `powerbi/measures.md` |
| **B** Reconciliation | **91 of 91** rows match between Power BI and pandas | `reports/measure_reconciliation.csv` |
| **C** Design questions | (a)–(d), each backed by pandas evidence | `powerbi/measures.md`, `reports/design_questions.csv` |
| **D** Claude-assisted measure | Claude's `AUM-Weighted Alpha` is correct as written: identical to mine on 12 slices, including the trap case | `claude/` |

## Structure

```
HW06/
├── README.md                          this file
├── HW06_DAX_Measure_Library.md        assignment brief
├── powerbi_dax_guide.md               DAX guide (as released)
├── powerbi/
│   ├── hw06.pbix                      the posted model + _Measures table + Measures report page
│   ├── measures.md                    Part A measure documentation and Part C design answers
│   ├── dax_measures.md                DAX for every measure in build order (copy-paste build sheet)
│   └── export_queries.md              the DAX query that produces reports/powerbi_values.csv
├── scripts/
│   ├── 01_reconcile_measures.py       Part B: pandas twin of every measure, then the comparison
│   ├── 02_design_questions.py         Part C: pandas evidence for design questions (a)–(d)
│   └── 03_alpha_edge_cases.py         Part D: AUM-Weighted Alpha edge cases and the values wrong versions would give
├── reports/
│   ├── powerbi_values.csv             91 values exported from DAX query view (measure, slice, value)
│   ├── measure_reconciliation.csv     91 rows: powerbi_value, pandas_value, abs_diff, match
│   ├── design_questions.csv           116 rows of evidence quoted in powerbi/measures.md, Part C
│   ├── alpha_edge_cases.csv           12 slices × 5 versions of AUM-Weighted Alpha (Part D)
│   ├── claude_alpha_test.csv          Power BI output of Claude's own test query (Part D)
│   └── alpha_comparison.csv           my measure vs Claude's on 12 slices, from Power BI (Part D)
└── claude/
    ├── model_metadata.md              the three INFO.VIEW exports: 92 columns, 13 relationships, 18 measures
    ├── dax_session.md                 the prompt sent to Claude and its full response
    └── verification.md                how Claude's measure was tested, edge cases, claims confirmed
```

## How to run

Run from the `HW06/` folder with Python 3.11 and pandas (I used the `HW02/_venv` environment).

```bash
python scripts/01_reconcile_measures.py   # ~3 s -> reports/measure_reconciliation.csv
python scripts/02_design_questions.py     # ~3 s -> reports/design_questions.csv
python scripts/03_alpha_edge_cases.py     # ~3 s -> reports/alpha_edge_cases.csv
```

All three scripts read only the released clean CSVs from `../HW05/`, the same files the posted `.pbix` was built from. `01_reconcile_measures.py` exits with code 1 and prints the failing rows if any row does not match.

To refresh `reports/powerbi_values.csv`, run the query in `powerbi/export_queries.md` in DAX query view and paste the grid into the file. The script accepts either the tab-separated grid as copied or a comma CSV.

## Part B — Reconciliation

### How the two sides stay independent

- **Pandas** never reads from Power BI. Each measure is a Python function over the CSVs that copies the DAX filter context. A slice is a set of `dim_date` dates plus a set of `dim_client` clients:
  - **Last balance:** the last snapshot date with rows inside the slice (`LASTNONBLANK`).
  - **LY / PM:** every date in the slice moved back one year / one month, keeping only dates that exist in `dim_date` (`SAMEPERIODLASTYEAR` / `DATEADD`). At the grand total this means LY reads 1 Dec 2023 and PM reads 1 Nov 2024.
  - **Fee Yield:** fees and AUM are filtered separately by the same slice, because they are two fact tables.
  - **AUM-Weighted Alpha:** the last date is found before the suspect filter, as in the DAX. Then rows with `is_return_suspect = 1` are dropped; 148 of them fall on 1 Dec 2024.
  - **Top 10:** clients are ranked by AUM at that same last date, and anyone tied at 10th is kept, as TOPN does. There were no ties: 10th and 11th differ by at least $14,000 in every slice.
- **Power BI** values come from one DAX query (`powerbi/export_queries.md`) that returns every slice in long format. Each value is converted to text with `& ""`, so the export is not rounded by the measures' format strings.
- Before computing anything, `load()` asserts that every fact row joins to `dim_date` and `dim_client`. Otherwise Power BI would put those rows in a blank row that no slice covers.

### Coverage (91 rows)

| Slice | Measures | Rows |
|---|---|---:|
| Grand total (`All`) | All 14 measures, plus the base measures `Total Fees` and `Net Flows` | 16 |
| By year, 2020–2024 | 0, 1, 4 (LY and YoY %), 6, 7, 8, 9, 10 | 45 |
| By client tier, 2024 (HNW, Retail, UHNW) | 1, 3, 4 (LY and YoY %), 7, 8, 9, 10, 11 | 27 |
| December 2024 | 1, 5 (PM and MoM %) | 3 |

`AUM (naive SUM)` is reconciled at the grand total and for every year. Both tools make the same mistake: they add 12 monthly balances per year, which gives $566.7 billion at the grand total against a true Ending AUM of $12.73 billion.

### Tolerance and result

| Class | Measures | Tolerance | Largest abs_diff |
|---|---|---:|---:|
| Currency and counts | AUM, fees, flows, Ending Clients | 0.01 | 0.000092 |
| Ratios, %, bps | YoY, MoM, Fee Yield, Organic Growth, Alpha, Top 10 share | 0.0001 | 0.00000000000013 |
| Text | Alpha Signal | exact | n/a |

**91 of 91 rows match.** Blank on both sides counts as a match: `Ending AUM LY`, `AUM YoY %` and `Organic Growth Rate` for 2020 are blank in both tools because there is no 2019.

### Mismatches

There were none on the first run, so neither side needed a fix. The only differences come from how numbers are stored, not from logic:
- Power BI turns numbers into text with 15 significant digits. That is why Retail Ending AUM exports as `533452497.889999` while pandas gives `533452497.89`.
- Pandas and the VertiPaq engine add up about 26,000 rows a year in a different order, so the sums differ in the 5th decimal (at most $0.000092 on an $88.6 billion sum).

Both differences are far inside the 0.01 tolerance.

To check that the comparison can fail, I ran the script on a test export with two planted errors: `Ending AUM` + $0.004 (inside tolerance) and `AUM MoM %` + 0.001 (outside tolerance). It reported 89 of 91, flagged exactly the two `AUM MoM %` rows and exited with code 1.

### Claude Code review

Claude Code drafted and reviewed the script in this session. What the review flagged and what I did about it:

| Flag | Action |
|---|---|
| A wrong-but-plausible pandas twin could "match" by sharing the DAX's mistake (e.g. summing AUM across months) | Kept `AUM (naive SUM)` as a deliberate control. Every other twin reads one snapshot date, and the naive figure is about 45× Ending AUM, so a summing error could not pass unnoticed |
| Top 10 could differ if clients tie at 10th place (TOPN keeps ties; `nlargest` would not) | Used `rank(method="min") <= 10` and checked the data: no ties in any slice |
| A measure missing from the Power BI export could be silently skipped | An outer merge marks any pandas row without a Power BI value as `match = False`. Unknown Power BI rows are printed |
| Formatted exports (`$12.73bn`, `4.21%`) cannot be compared to the cent | The export query converts raw values to text with `& ""`; `to_number` also strips `$`, `,` and `%` as a fallback |
| Fact rows that do not join to `dim_date` / `dim_client` would make the totals differ for a reason unrelated to the measures | Added asserts in `load()`; all fact rows join |
| `DATA_DIR` points at `../HW05/` with the download's `(1)` file names | Accepted: these are the released files the `.pbix` uses. The path is one constant at the top of the script |

## Part D — Claude-assisted measure

I chose **measure 9, `AUM-Weighted Alpha`**, because it has the most ways to go wrong. A plausible version could:
- use `LASTDATE`, which returns 31 December and comes back blank
- average year-to-date alpha across months
- include suspect returns
- remove suspect rows *before* finding the last date

1. **Metadata.** The three INFO.VIEW queries are in `claude/model_metadata.md`, pasted unedited: 92 columns, 13 relationships and 18 measures.
2. **Prompt.** The prompt in `claude/dax_session.md` adds what the metadata cannot say:
   - the grain of `fact_portfolio_snapshot`
   - that `aum` is a balance and `active_alpha_ytd` is year-to-date and restarts every January
   - what `is_return_suspect` means
   - the exact business definition
   - the three report places the measure must work in

   My own `AUM-Weighted Alpha` and `Alpha Signal` were removed from the measure list so Claude could not copy them. The prompt deliberately does not say in which order to apply "last snapshot" and "exclude suspects".
3. **Session.** The assignment names Claude Desktop. I ran the session instead as a fresh Claude agent started from Claude Code. It had no access to my files or the earlier conversation and was told not to use tools, so it saw only the prompt. `dax_session.md` records this, along with the message exactly as sent and the response verbatim.
4. **Verification** (`claude/verification.md`). Claude's measure ran as written and its test query ran unchanged. It matches pandas and my measure on all 12 slices. The slices were chosen so that each wrong version would give a different number. The decisive one is client 1796: every snapshot from August to December 2024 is flagged, so the correct answer is blank. A version that drops suspects first would report July's +37.5%, and Claude's returns blank. I changed nothing in the DAX.

   Two of Claude's claims were confirmed:
   - `MAX ( snapshot_date )` picks the same date as `LASTNONBLANK`.
   - Ending AUM − weight AUM equals the suspect rows' AUM: $15,543,506.10 on 1 Dec 2024, which matches pandas exactly.

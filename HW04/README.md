# HW4: Cleaning the Wildcat Capital Data

MIS3060 Business Intelligence with AI · Carl Soderman

This folder audits, cleans and validates the eight-table Wildcat Capital warehouse extract. The raw files are never modified. The clean copy, the audit trail and the before/after scorecard are all produced by three scripts.

## Structure

```
HW04/
├── README.md                     this file
├── HW04_Data_Cleaning.md         assignment brief
├── decision_log.md               Part B: one entry per issue (D01-D26), written before the cleaning code
├── scripts/
│   ├── dq_config.py              shared schema: expected types, keys, allowed values, ranges, 13 relationships
│   ├── 01_profile.py             Part A: generic profiler + 4 groups of checks (ERROR/WARN/INFO)
│   ├── 02_clean.py               Part C: one asserted transformation at a time, quarantine, audit trail
│   └── 03_validate.py            Part D: check_referential_integrity(), rules, reconciliations, IQR, scorecard
├── data/
│   ├── raw/                      the 8 source files (renamed: "dim_date (1).csv" -> dim_date.csv, etc.)
│   ├── clean/                    the 8 clean files (same names and columns + flag_* columns) and README_clean.md
│   └── audit/                    cleaning_log.csv, value_changes.csv, quarantine_dim_client_duplicates.csv,
│                                 quarantine_fact_transactions_orphans.csv
└── reports/
    ├── profile_raw.csv           one row per column: nulls, distinct, shapes, parse failures, whitespace, min/max
    ├── dq_summary_raw.csv        108 findings (13 ERROR, 15 WARN, 80 INFO)
    ├── profile_clean.csv, dq_summary_clean.csv   same profiler on the clean copy: 0 ERROR; remaining WARNs are
    │                             flagged or documented "leave as is" items
    ├── ri_results.csv            13 relationships x raw/clean
    ├── rule_checks.csv           50 rules x raw/clean
    ├── reconciliations.csv       8 recomputed-vs-stored comparisons x raw/clean
    ├── outliers_iqr.csv          IQR fences on 5 unbounded numeric columns
    ├── data_quality_scorecard.csv  one row per table per stage
    └── cleaning_report.md        Part E: report for the portfolio committee
```

## How to run

Run from the `HW04/` folder with Python 3.11, pandas and numpy. I used the `HW02/_venv` environment; any environment with pandas works.

```bash
python scripts/01_profile.py      # ~1 min  -> reports/profile_raw.csv, dq_summary_raw.csv
python scripts/02_clean.py        # ~10 s   -> data/clean/*, data/audit/*  (stops on any failed assert)
python scripts/03_validate.py     # ~30 s   -> reports/ri_results.csv ... data_quality_scorecard.csv
```

`01_profile.py --data-dir data/clean --stage clean` profiles the clean copy in the same way.

## Headline results

| | Raw | Clean |
|---|---:|---:|
| Rows (8 tables) | 555,401 | 555,176 (+225 quarantined) |
| Relationships at 100% match | 11 of 13 | 13 of 13 |
| transactions → security match | 0% (`45.0` vs `45`) | 100% |
| Rule-check failures (50 rules) | 3,262 | 75 (risk profile not on file, a documented limitation) |
| Trade amount = shares × price | 99.58% | 100% |

`raw rows = clean rows + quarantined rows` is asserted for every table. The 4 untouched dimension files are byte-identical to raw. Every logged value change was cross-checked against a cell-by-cell raw/clean diff.

## How the AI tools were used, and what review flagged

**Process note:** the assignment asks for Claude Desktop to draft each script and Claude Code to review it. For this submission, Claude Code (in VS Code) both drafted and reviewed the scripts. I ran each script, read its output, and fixed what review and the asserts surfaced before each commit. The list below is what review flagged and what was done about it.

| # | Script | What was flagged | What I did |
|---|---|---|---|
| 1 | 01_profile.py | The near-duplicate name check assumed the copy always has the *shorter* last name, so it misreported 2 of 25 pairs (889 Pace / 2515 Pacen, 1193 Lee / 2512 Leen) | Rewrote it as an order-independent "differs by one trailing character" check. Now reports the higher ID of each pair, which is the unreferenced copy in all 25 |
| 2 | 01_profile.py | The suspicious-repeated-value check emitted 13 separate findings for fee amounts 0.65–0.80 (all side effects of the $1,000 AUM floor) | Collapsed it to one finding per column with the top values listed |
| 3 | 01_profile.py | The RI check normalised `45.0`→`45` before counting, so the 197,175-row text-join failure was reported with 0 rows affected | Split it into "orphan keys" and a separate "text-exact join fails (key format differs)" ERROR |
| 4 | 01_profile.py | No generic check for leading zeros or literal `"None"`, the two traps the brief warns about | Added both as INFO checks (232 zips, 6 certifications) |
| 5 | 02_clean.py | The orphan-quarantine log note computed `x.client_id.nunique() and mask.sum()`, which is meaningless | Computed the distinct orphan IDs before the quarantine |
| 6 | 02_clean.py | pandas wrote CRLF line endings on Windows, so untouched tables differed from raw byte for byte | Set `lineterminator="\n"` and verified the 4 untouched dimensions are byte-identical (`cmp`) |
| 7 | 02_clean.py | `value_changes.csv` logged 131 `security_id` conversions on rows later quarantined, and the quarantine file held the converted values instead of the originals | The quarantine file now keeps the raw row and value_changes only logs surviving rows. Re-verified: 199,222 logged = 199,222 changed |
| 8 | 03_validate.py | Filling blanks with "Unknown" would have pushed client completeness to 100% and hidden 75 missing risk profiles | Added `missing_tokens` to the config; completeness and a "value on file" rule count "Unknown" as missing |
| 9 | 03_validate.py | The final assert excluded failures with a regex on rule names | Replaced it with an explicit `KNOWN_LIMITATIONS` list tied to decision D03 |
| 10 | decision_log.md | Three evidence figures were stated before measurement (fee range on floor rows, median floor return, small-account share), and a post-run note named the wrong client (2524 instead of 2517) | Measured each one and corrected the text: 0.65–0.80, −94%, 78% under $100k, client 2517 |

Commits are one or more per part (A–E), each describing what changed.

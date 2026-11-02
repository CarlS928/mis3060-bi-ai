# HW5: Modeling the Wildcat Capital Data as a Star Schema in Power BI

MIS3060 Business Intelligence with AI · Carl Soderman

This folder works out how the eight clean Wildcat Capital tables fit together: their keys, the grain of each fact table, and how every number may be added up. It then builds that design as a star schema in Power BI. No tables or columns were added or changed: the eight CSVs are used exactly as released. Every claim in `star_design.md` is backed by one of three scripts, and each script stops on a failed assert.

## Structure

```
HW05/
├── README.md                          this file
├── HW05_Star_Schema_and_Power_BI.md   assignment brief
├── powerbi_guide (1).md               Power BI guide for Part D (as released)
├── star_design.md                     Parts A, B, C, E and F
├── *.csv                              the 8 clean tables, as released (some named "… (1).csv" by the download)
├── scripts/
│   ├── 01_keys.py                     Part A: PK uniqueness, FK integrity, which dim_date column the fact dates match
│   ├── 02_grain.py                    Part B: uniqueness of each declared grain, against alternative candidates
│   └── 03_measures.py                 Part C: reconciliations and "right way vs wrong way" sums for every measure
├── reports/
│   ├── pk_checks.csv                  8 tables: rows, distinct, blanks, unique
│   ├── fk_checks.csv                  13 foreign keys: blanks, matched, orphans, match rate
│   ├── date_join.csv                  fact date columns vs dim_date[date] and dim_date[date_id]
│   ├── grain_checks.csv               3 declared grains + 5 alternatives tested
│   └── measure_checks.csv             24 checks behind the Part C classifications
└── powerbi/
    ├── hw05.pbix                      Part D model (~21 MB, under GitHub's 100 MB limit)
    └── model_view.png                 Model view: 8 tables, 13 relationships
```

## How to run

Run from the `HW05/` folder with Python 3.11 and pandas. I used the `HW02/_venv` environment; any environment with pandas and numpy works.

```bash
python scripts/01_keys.py       # ~2 s  -> reports/pk_checks.csv, fk_checks.csv, date_join.csv
python scripts/02_grain.py      # ~3 s  -> reports/grain_checks.csv
python scripts/03_measures.py   # ~2 s  -> reports/measure_checks.csv
```

The scripts find each CSV by table name, so `dim_date (1).csv` and `dim_date.csv` both work. They only read the data and never modify it. `02_grain.py` and `03_measures.py` reuse the loader in `01_keys.py`.

To open the model, open `powerbi/hw05.pbix` in Power BI Desktop. If the CSVs have moved, point the data source at this folder (Transform data → Data source settings → Change source).

## Headline results

| | Result |
|---|---|
| Primary keys unique, no blanks | 8 of 8 |
| Foreign keys at 100% match, 0 orphans | 13 of 13 (2 between dimensions, 11 from facts) |
| Fact dates matching `dim_date[date]` / `dim_date[date_id]` | 100% / 0% |
| Blank `fact_transactions[security_id]` | 101,528 rows, exactly the Deposit / Withdrawal / Advisory Fee rows |
| Declared grains unique | 3 of 3: fees = client × month, snapshot = client × month, transactions = one transaction (`txn_id`) |
| Fact measures classified | 2 additive, 3 semi-additive, 6 non-additive |
| Power BI relationships | 13: 11 active, 2 inactive (`dim_client → dim_advisor`, `dim_security → dim_benchmark`) |
| Power BI row-count cards | All 8 match the handout (25 / 8 / 2,500 / 1,827 / 500 / 122,197 / 129,547 / 298,572) |

## How the AI tools were used, and what review flagged

**Process note:** the brief asks for Claude Desktop to draft each script and Claude Code to review it. As in HW4, Claude Code (in VS Code) both drafted and reviewed the scripts for this submission, and also reviewed my Power BI model from screenshots and the saved `.pbix`. I built the Power BI model myself, ran each script, and checked the results in Power BI. The list below is what review flagged and what was done about it.

| # | Where | What was flagged | What I did |
|---|---|---|---|
| 1 | Power BI | My first attempt at `fact_fees → dim_client` used `advisor_id` on both sides; Power BI refused with "duplicate value '14'", because `dim_client[advisor_id]` is not unique | Rebuilt it on `client_id`. Changed the cross-filter direction from the default *Both* to *Single* |
| 2 | Power BI | One relationship was `fact_portfolio_snapshot[advisor_id] → dim_client[client_id]`. Power BI accepted it, because both are whole numbers, but it would have matched advisor 14 to client 14 and linked snapshots to only 25 clients | Edited it to `fact_portfolio_snapshot[client_id] → dim_client[client_id]` and re-checked all 13 against the Part A list |
| 3 | Power BI | Key columns such as `dim_client[advisor_id]` defaulted to Σ (summarize), so a visual would add up IDs | Keys are to be set to *Don't summarize*; Part C lists every key and flag as a non-measure |
| 4 | Power BI | Model layout had long, overlapping lines | Rearranged: shared dimensions (client, advisor) above the facts, date below, benchmark next to security so the two inactive links are short |
| 5 | Power BI | The row-count cards' query names read `Sum(…)` | Checked the `.pbix`: every card uses aggregation *Count*, not Sum, and all 8 values match the handout |
| 6 | 02_grain.py | The docstring said coarser candidate keys are *not* unique, but two alternatives (`client_id + fee_date + fee_type`, `client_id + year + month`) are unique too | Corrected the docstring; `star_design.md` explains why `fee_type` and `year`/`month` are not part of the grain |
| 7 | star_design.md | Part E stated the Power BI checks (row counts, single `(Blank)` row) as passed before they could be read from the `.pbix`, whose data model is compressed | I checked them in Power BI Desktop; the text now lists the verified counts |
| 8 | star_design.md | Several measure classifications depended on assumptions (fee `amount` derived from AUM × bps, `aum_basis` = snapshot AUM, alpha = return − benchmark, trade `amount` = shares × price) | `03_measures.py` asserts each reconciliation (all 100%) instead of assuming it |
| 9 | .gitignore | `*.csv` is ignored repo-wide and the exception covered only `HW*/*.csv`, so `reports/*.csv` would not have been committed and the links in `star_design.md` would break | Added `!HW05/**/*.csv`, matching the HW4 rule |

**Known limitations, documented rather than fixed:** four tables keep the "(1)" from the download in their file names and Power BI table names (`dim_advisor (1)`, etc.). The scripts and model work with them as they are, and `star_design.md` refers to the tables without the suffix.

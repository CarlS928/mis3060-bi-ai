# HW8: Wildcat Capital Insights, a multi-page Streamlit app

MIS3060 Business Intelligence with AI · Carl Soderman

**App URL:** *(added after deployment, Part E)*

> *"Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."*

The app rebuilds my Assignment 7 Power BI report (*Where did 2024 growth come from?*) in Streamlit, adds an advisor and a client drill-down, and takes every number from a tested metrics module that mirrors my Assignment 6 measures.

| Part | Status | Where |
|---|---|---|
| **A** App spec | Done | [spec.md](spec.md), [design/](design/) |
| **B** Data layer & metrics | Done | [wildcat/data.py](wildcat/data.py), [wildcat/metrics.py](wildcat/metrics.py) |
| **C** Pages | Done (About summary in Part F) | [streamlit_app.py](streamlit_app.py), [app_pages/](app_pages/) |
| **D** Tests & reconciliation | **34 tests pass**; 5 on-screen numbers match Assignment 6 and the Power BI report | [tests/test_metrics.py](tests/test_metrics.py), [screenshots/](screenshots/), below |
| **E** Deployment & README | Deploy-ready, tested from the repo root and on the minimum package versions; URL pending | below |
| **F** AI use | To do | |

## Pages

| Page | Question it answers | Assignment 7 page it replaces or extends |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from (markets or new money), and which tiers and regions drove it? | Rebuilds Page 1 (Growth Drivers); its segment section rebuilds Page 2 (Segment Detail) through the Client tier filter |
| **Advisor Explorer** | Which advisors grew faster or slower than the firm, and what does one advisor's book look like? | New; its top 10 clients table extends Page 2 |
| **Client Explorer** | Which clients match a profile, and is one client beating their benchmark? | New |
| **About** | How is each KPI defined, what are the data's limits, and where does each summary number come from? | Extends the Page 1 caveat and the Assignment 6 measure library |

Shared sidebar filters (Year, Client tier, Region) apply to every page and are stated in each page's caption.

## How to run and test locally

From the `HW08/` folder, with Python 3.12:

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install pytest                # for the tests only

streamlit run streamlit_app.py    # opens http://localhost:8501
pytest -q                         # or: python -m pytest -q
```

The empty `conftest.py` in `HW08/` puts this folder on pytest's import path, so the tests can `import wildcat`.

## Part D: Tests and reconciliation

### 1. Tests: `tests/test_metrics.py`

The tests call `wildcat/metrics.py` on the tables from `wildcat/data.py`, the same functions the pages call; they never import the app. The expected values are the reconciled Assignment 6 and 7 values (Power BI = pandas), to the cent.

| Test | What it asserts | Source of the expected value |
|---|---|---|
| `test_monthly_table_shape` | 4,500 rows, no duplicate month × tier × advisor, no missing values, Jan 2020 – Dec 2024 | ICE 13 Checkpoint 2a |
| `test_2024_firm_kpis` | Ending AUM $12,729,572,078.86 · Total Fees $48,714,005.93 · Net Flows $77,513,055.26 · Effective Fee Rate 45.53 bps | ICE 13 Checkpoint 2b; A6 (measures, Part C(b)) |
| `test_2024_checkpoint_display` | The same four as the app shows them: $12.73B, $48.7M, $77.5M, 45.5 | ICE 13 Checkpoint 2b |
| `test_2024_balances_and_rates` | Ending Clients 2,325 · Avg AUM per Client · Fee Yield 43.15 bps · AUM-Weighted Alpha 1.448% · "In line" | A6 reconciliation |
| `test_2024_growth_split` | Ending AUM LY $10.64B · YoY 19.58% · **Market Change $2,007,087,286.60** · **Organic Growth 0.728%**; LY + flows + market = Ending AUM | A6 / A7 reconciliation |
| `test_2024_segment_uhnw` | UHNW growth split, 244 clients, Fee Yield 36.14 bps, alpha 1.41% "In line" | A7 tier rows and Page 2 cards |
| `test_2024_segment_northeast` | Northeast growth split | A7 region rows |
| `test_segments_add_up_to_the_firm` | The three tiers add up to the firm for every growth-split balance and flow | — |
| **`test_trap_ending_aum_is_not_a_sum_of_months`** | Summing 2024's monthly balances gives $135.46B (A6 `AUM (naive SUM)`); `ending_aum` is the December balance, not that sum | A6 measure 0 |
| `test_trap_rates_are_not_averaged` | Averaging the 300 monthly fee rates is more than 1 bps off the rate rebuilt from sums | — |
| **`test_first_year_has_no_prior_year`** | 2020: LY, YoY %, Market Change and Organic Growth are NaN (never 0); shown as `n/a` | A6 (blank for 2020) |
| `test_every_year_matches_assignment_6` | Ending AUM and YoY % for 2020–2024 | A6 reconciliation |
| `test_alpha_excludes_suspect_returns` | Retail 2024 alpha 2.40% ("Outperforming"); 7.62% if the suspect rows were kept | A6 Part C(c) |
| `test_alpha_does_not_fall_back_to_an_earlier_month` | Client 1796 (last five 2024 returns suspect): alpha NaN, not July's +37.5% | A6 Part C(c) |
| `test_client_table_matches_firm` | The client-month table gives the same firm Ending AUM, clients and alpha | — |
| `test_money_format` (8 cases) | `-$1.2M` with the sign first; `n/a` for NaN/None (not `$nanK`) | Part B rule |
| `test_alpha_signal_thresholds` (6) / `test_growth_gap_flag` (5) | Boundaries at ±2% and ±1.5 pts | A6 measure 10; spec |

**Output** (`pytest -q`, run from `HW08/`):

```text
..................................                                       [100%]
34 passed in 1.67s
```

**Do the tests catch a real mistake?** I planted two bugs in a copy of `metrics.py`, ran the tests, and restored the file:

| Planted bug | Result |
|---|---|
| `ending_aum` sums every month in the selection (the balance trap) | **10 failed**, 24 passed: the firm, segment, growth-split, trap, first-year and every-year tests |
| `weighted_alpha` divides by all AUM, so suspect rows dilute the weight | **4 failed**, 30 passed: firm alpha, the Retail suspect test, the client-1796 test and the client-table test |

### 2. Running the tests

`pytest -q` and `python -m pytest -q` both pass from `HW08/`. Without `conftest.py`, plain `pytest -q` stops with `ModuleNotFoundError: No module named 'wildcat'`.

### 3. App check

Screenshots of each page with the 2024 default filters (Year 2024, all tiers, all regions) are in [screenshots/](screenshots/): [growth_overview.png](screenshots/growth_overview.png), [advisor_explorer.png](screenshots/advisor_explorer.png), [client_explorer.png](screenshots/client_explorer.png), [about.png](screenshots/about.png).

**On-screen numbers vs. Assignment 6 and the Assignment 7 Power BI report** (same filters):

| On screen (page · element · filters) | App shows | `metrics.py` value | Assignment 6 (`HW06/reports/measure_reconciliation.csv`) | Assignment 7 Power BI (card · `HW07/reports/kpi_reconciliation.csv`) | Match |
|---|---|---|---|---|---|
| Growth Overview · Ending AUM card · 2024, all | **$12.73B** (+19.6% vs 2023) | $12,729,572,078.86 | Ending AUM \| year=2024: $12,729,572,078.86; AUM YoY % 19.583% | **$12.73bn**, AUM YoY % 19.6% · $12,729,572,078.86 | ✅ |
| Growth Overview · Net Flows card · 2024, all | **$77.5M** | $77,513,055.26 | $77.5m in 2024 (A6 measure library, Net Flows) | **$77.51M** · $77,513,055.26 | ✅ |
| Growth Overview · Market Change card · 2024, all | **$2.01B** | $2,007,087,286.60 | Derived from A6 rows: $12,729,572,078.86 − $10,644,971,737.00 − $77,513,055.26 = $2,007,087,286.60 | **$2.01bn** · $2,007,087,286.60 | ✅ |
| Growth Overview · Organic Growth Rate card · 2024, all | **0.73%** | 0.7282% | Organic Growth Rate \| year=2024: 0.7282% | **0.73%** · 0.7282% | ✅ |
| Growth Overview · AUM-Weighted Alpha card · 2024, Client tier = UHNW (Power BI: Page 2 after drill-through on UHNW) | **+1.41%**, In line | 1.40966% | AUM-Weighted Alpha \| tier=UHNW\|year=2024: 1.40966%, "In line" | **1.41%**, Alpha Signal In line · 1.40966% | ✅ |

The Client Explorer also reproduces the Power BI Page 2 top 10 table: with Client tier = UHNW, the ten largest clients are the same ten in the same order, e.g. Amber Sanchez (#1001) $82,386,643, +21.8% YoY, +2.66% alpha, Outperforming, as in [design/powerbi_page2_segment_detail.png](design/powerbi_page2_segment_detail.png).

Two display differences, both rounding only: the app writes billions as `B` (`$12.73B`) where Power BI wrote `bn`, and Avg AUM per Client shows `$5.5M` (one decimal for millions in `money()`) where the Power BI card showed `$5.48M`.

**Side by side:** [design/side_by_side_growth.png](design/side_by_side_growth.png) puts the Power BI Growth Drivers page next to the Streamlit Growth Overview (built by `design/make_side_by_side.py`).

![Power BI vs Streamlit](design/side_by_side_growth.png)

## Part E: Deployment

### Streamlit Community Cloud settings

| Setting | Value |
|---|---|
| Repository / branch | `CarlS928/mis3060-bi-ai` · `main` |
| Main file path | `HW08/streamlit_app.py` |
| Python version (Advanced settings) | 3.12 |
| Dependencies | `HW08/requirements.txt` (Community Cloud reads the file next to the main file first) |
| Theme | `.streamlit/config.toml` at the **repository root**, a copy of `HW08/.streamlit/config.toml` (Community Cloud reads the theme only from the root) |
| Visibility | Public: if the repository is private, open the app → **Share → Make this app public**, then check it in an incognito window |

### Deployment readiness checks

| Check | How it was verified |
|---|---|
| **Every imported package is listed, with real minimums** | The app imports only `streamlit`, `pandas` and `plotly` (plus the standard library). `streamlit>=1.50` was not enough: under 1.50 the pages fail with `metric() got an unexpected keyword argument 'delta_arrow'`, and `st.plotly_chart(alt=...)` (chart alt text) first appears in **1.65**. With exactly `streamlit 1.65.0`, `pandas 2.2.3`, `plotly 5.20.0`, all four pages run in all seven filter scenarios and the 34 tests pass. Pytest and Pillow are local tools only and are not listed |
| **Paths are relative to the code file** | `wildcat/data.py` builds the data folder from `Path(__file__).resolve().parent.parent / "data" / "wildcat"`; `st.Page` paths are relative to `streamlit_app.py`. Run from the **repository root** (`streamlit run HW08/streamlit_app.py`, as Community Cloud does), every page loads |
| **Data is in the repo** | The six CSVs (34 MB, largest 16.9 MB, all under GitHub's 100 MB limit) are committed in `HW08/data/wildcat/`. The repository's root `.gitignore` ignores `*.csv`, so it has an exception, `!HW08/**/*.csv` |
| **`.venv/` stays out** | `HW08/.gitignore` lists `.venv/`, `__pycache__/` and `.pytest_cache/`; the root `.gitignore` also ignores `.venv/` |
| **Loads once per session** | `load_data()` in `streamlit_app.py` is `@st.cache_data`: the CSVs are read once (about 3 s on first load), then every page and filter change uses the cached tables |
| **Empty states** | Each page was run with no tier, no region, a one-tier/one-region selection, 2020 (no prior year) and 2022 (AUM fell): warnings instead of tracebacks, `n/a` instead of fake zeros |

## Known limitations

- **Data:** synthetic; Market Change is a residual (it includes joiners and leavers in 2021–2023); suspect returns are excluded from alpha; `fact_fees` misses about 5% of client-months; tiers are current tiers. Details are on the About page.
- **Advisor gap flag** uses AUM growth, which mixes the advisor's flows with market moves on their clients' portfolios. An advisor with more UHNW (market-driven) clients can look ahead in a strong market without winning new money.
- **Page filters reset when you leave a page.** The shared sidebar filters persist; the Advisor and Client Explorer filters (advisor, risk profile, AUM range, client) return to their defaults when you come back, because Streamlit removes the state of widgets that are not drawn.
- **Risk profile** filters only the Client Explorer (the monthly table has no risk-profile grain; see spec.md).
- **Cold start:** on Community Cloud an app that has slept takes up to a minute to wake, and the first page load reads 34 MB of CSVs.
- **Number formats:** billions show as `B` (`$12.73B`), where the Power BI report used `bn`.

## Folder structure

```
HW08/
├── streamlit_app.py        entry point: page config, cached load, shared sidebar, st.navigation
├── app_pages/              growth_overview.py, advisor_explorer.py, client_explorer.py, about.py
├── wildcat/
│   ├── data.py             load_tables, build_monthly, client_snapshots, client_year_summary
│   ├── metrics.py          KPI functions (no Streamlit)
│   └── ui.py               Streamlit helpers shared by the pages (filters, captions, empty states, charts)
├── tests/test_metrics.py   34 pytest tests
├── conftest.py             empty: lets pytest import wildcat
├── data/wildcat/           the six Wildcat Capital Clean CSVs (copied from HW05, the files A6 and A7 reconciled against)
├── design/                 Power BI page screenshots, Power BI → Streamlit map, side-by-side image
├── screenshots/            one screenshot per app page, 2024 defaults
├── .streamlit/config.toml  theme
├── requirements.txt
├── spec.md
└── README.md
```

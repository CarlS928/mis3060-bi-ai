# HW8 App Spec: Wildcat Capital Insights

**The request:** *"Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."*

The app rebuilds my Assignment 7 Power BI report ("Where did 2024 growth come from?") in Streamlit and extends it with an advisor and a client drill-down. Every number comes from `wildcat/metrics.py`, whose functions mirror my Assignment 6 measures and are tested against the verified Assignment 6 and 7 values (Part D).

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director (the Assignment 7 audience): reads the top, rarely explores | Where did this year's AUM growth come from (markets or new money), and which client tiers and regions drove it? |
| **Advisor Explorer** | Head of advice / regional managers; an advisor checking their own book | Which advisors are growing faster or slower than the firm, and what does one advisor's book look like? |
| **Client Explorer** | Advisors and client-service staff preparing a client review | Which clients match a profile (risk, size), and is one client beating their benchmark? |
| **About** | Anyone who needs to trust a number: compliance, a new analyst, the grader | How is each KPI defined, what are the data's limits, and where does the summary's every number come from? |

## 2. Design from Power BI

The two Assignment 7 report pages are in `design/`:

| Assignment 7 page | Screenshot |
|---|---|
| Page 1: Growth Drivers | [design/powerbi_page1_growth_drivers.png](design/powerbi_page1_growth_drivers.png) |
| Page 2: Segment Detail (drill-through on client tier) | [design/powerbi_page2_segment_detail.png](design/powerbi_page2_segment_detail.png) |

Page-level map (also in [design/powerbi_to_streamlit_map.md](design/powerbi_to_streamlit_map.md)):

| Power BI report page | Streamlit app page | Relationship |
|---|---|---|
| Page 1: Growth Drivers | **Growth Overview** (top half) | Rebuilt |
| Page 2: Segment Detail (tier drill-through) | **Growth Overview** (segment section, follows the Client tier filter) + **Advisor Explorer** drill + **Client Explorer** list | Rebuilt and split |
| — | **Advisor Explorer** | **Added** |
| — | **Client Explorer** | **Added** |
| Caveat text box + Assignment 6/7 documentation | **About** | Rebuilt and extended |

### Page 1: Growth Drivers → Growth Overview

| # | Power BI visual | Streamlit element | Status |
|---|---|---|---|
| 1 | Dynamic insight title (`Title Growth Drivers`) | `st.subheader` with an f-string built from `growth_split()`, with the same guards as the DAX: first year, AUM fell, a negative part | Rebuilt |
| 2 | Year slicer (single select, saved on 2024) | Sidebar `st.selectbox("Year", key="year")`, default 2024 | Rebuilt |
| 3 | Risk profile slicer | Moved to the **Client Explorer** as a page filter | **Changed** (see below) |
| 4 | Card: Ending AUM, reference label AUM YoY % | `st.metric("Ending AUM", money(...), delta=YoY %)` | Rebuilt |
| 5 | Card: Net Flows | `st.metric` | Rebuilt |
| 6 | Card: Market Change | `st.metric` (shows `n/a` for 2020) | Rebuilt |
| 7 | Card: Organic Growth Rate | `st.metric` | Rebuilt |
| 8 | Waterfall: Ending AUM LY → Net Flows → Market Change → Total | Plotly `go.Waterfall`, measures `absolute, relative, relative, total`; y-axis from $0 | Rebuilt |
| 9 | Stacked bar by client tier: Net Flows + Market Change, sorted by AUM change, insight title | Plotly `px.bar(orientation="h", barmode="relative")`, sorted descending, title from the data ("UHNW drove 76% of 2024 growth…") | Rebuilt |
| 10 | Stacked bar by region, same encoding | Same function as #9, called with `region` | Rebuilt |
| 11 | Caveat text box (About Market Change) | `st.caption` under the waterfall; the full caveat is on the About page | Rebuilt |
| — | Edited interactions: clicking a tier/region bar filters the cards and waterfall | Sidebar Client tier / Region filters do this instead | **Changed** |
| — | AUM trend | Plotly line: Ending AUM by month, selected year (accent) vs prior year (grey, dashed), from $0. Same chart as Page 2 visual 8, now on the overview | Rebuilt (moved) |

### Page 2: Segment Detail → Growth Overview segment section + explorers

| # | Power BI visual | Streamlit element | Where | Status |
|---|---|---|---|---|
| 1 | Back button | Not needed: the sidebar navigation is always visible | — | Dropped |
| 2 | Dynamic subtitle ("UHNW clients · 2024 · all regions · all risk profiles") | A caption under every page title, stating the active filters | All pages | Rebuilt, extended to every page |
| 3–7 | Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha + Alpha Signal | `st.metric` row; Alpha Signal shown as the delta text | Growth Overview (segment section), and per advisor on the Advisor Explorer | Rebuilt |
| 8 | Line: Ending AUM by month, this year vs last year (dashed) | Plotly line, same encoding | Growth Overview (AUM trend), and per advisor | Rebuilt |
| 9 | Table: top 10 clients by Ending AUM, with YoY %, alpha, signal; data bars; colour rule on alpha | `st.dataframe` + `st.column_config` (`ProgressColumn` for Ending AUM in place of data bars, `NumberColumn` formats). Alpha Signal stays a text column | Advisor Explorer drill (top 10 of one advisor); Client Explorer (full list, sortable) | Rebuilt; colour rule **changed** |

### Changes from Power BI, and why

| Change | Why |
|---|---|
| **Drill-through on tier → Client tier filter in the sidebar** | Streamlit has no right-click drill-through. A sidebar filter does the same job, stays visible, and carries to every page through `st.session_state`, as "Keep all filters" did |
| **Click-to-filter on bars → Region filter in the sidebar** | Power BI's edited interactions changed the cards silently until I fixed the title in Assignment 7 (filter audit). A sidebar filter is always stated in the page caption, so nothing changes silently |
| **Risk profile slicer moves to the Client Explorer** | The aggregated monthly table is month × client tier × advisor (4,500 rows), the grain the KPI functions are tested on. Adding risk profile would multiply it by six. Risk profile is a client attribute, so it filters the client list, where it is most useful |
| **Alpha colour rule → text signal** | The assignment asks for `st.column_config`, not pandas Styler, and `column_config` cannot colour one cell by value. The Alpha Signal column carries the same information as text, which is also accessible without colour |
| **AUM trend moves to the overview** | The overview needs a trend (required content). The segment trend is the same chart once the Client tier filter is set, so it is not repeated |

### What I add beyond Power BI

- **Advisor Explorer:** a scorecard of all 25 advisors with a gap vs. the firm and a flag, and a drill-down into one advisor (KPIs, trend, top 10 clients)
- **Client Explorer:** client list with risk-profile, AUM-range and suspect-return filters, a CSV download, and a one-client view of return vs. benchmark
- **Region as a shared filter** (Power BI had region only as a chart axis)
- **Tests:** `tests/test_metrics.py` asserts the Assignment 6 values against the same functions the pages call, including a trap test (Ending AUM is not a sum of months) and a first-year test
- **Empty states** for any filter combination with no data
- **About page:** KPI definitions, data limitations and an audited AI-assisted summary

## 3. Data plan

`streamlit_app.py` loads the six CSVs once with `@st.cache_data` wrappers around `wildcat/data.py`. Pages only filter the two cached tables:

| Table | Built by | Grain | Rows | Used by |
|---|---|---|---:|---|
| `monthly` | `build_monthly()` | month × client tier × advisor | 4,500 (60 × 3 × 25) | Growth Overview, Advisor Explorer scorecard and KPIs |
| `clients` | `client_snapshots()` | client × month | 129,547 | Advisor Explorer top 10, Client Explorer |

The `dim_benchmark` table is joined into `clients` (benchmark name for the client detail view). Region always comes through the fact table's own `advisor_id`, as in the Power BI model.

### Balances vs. flows

| Column / measure | Kind | Rule in `metrics.py` |
|---|---|---|
| `ending_aum` → `ending_aum()`, Ending AUM LY | **Balance** | Sum across clients, tiers, advisors in the **last month** of the selection that has snapshots. Never summed across months |
| `clients` → `ending_clients()` | **Balance** | Same last month |
| `alpha_num`, `alpha_den` → `weighted_alpha()` | **Balance** (YTD alpha, read at the last month) | `Σ(aum × alpha) ÷ Σ aum` at the last month, suspect returns excluded. The last month is found before suspects are dropped |
| `fees` → `total_fees()` | **Flow** | Summed over every month in the selection |
| `net_flows` → `net_flows()` | **Flow** | Deposits − Withdrawals, summed |
| Market Change | **Flow** (a derived change) | `(Ending AUM − Ending AUM LY) − Net Flows`; NaN for 2020 |
| Effective Fee Rate, Fee Yield, Organic Growth, AUM YoY % | **Rate** | Rebuilt from the sums above, never averaged |

`fee_yield_bps()` divides by `Σ ending_aum` over the months in the selection. That is a sum of balances, but it is the correct denominator: fees are charged monthly on each month's balance, and the × 12 turns twelve monthly balances back into one year (Assignment 6, measure 7).

### Per page

| Page | Table | Filter | Measures |
|---|---|---|---|
| Growth Overview | `monthly` | Tier + region, **all years** (for LY and the trend) | `growth_split()`, `ending_clients`, `avg_aum_per_client`, `fee_yield_bps`, `weighted_alpha` |
| Advisor Explorer | `monthly` (scorecard, one-advisor KPIs, trend); `clients` (top 10) | Tier + region; firm benchmark = same year and tiers, **all regions** | `growth_split()`, `ending_clients`, `effective_fee_rate_bps`, `weighted_alpha` |
| Client Explorer | `clients` | Tier + region + page filters | `ending_aum`, `weighted_alpha` per client; `return_ytd` vs `benchmark_return_ytd` for one client |
| About | none (static text) | — | — |

**Advisor gap vs. firm:** advisor AUM YoY % − firm AUM YoY % (percentage points). The firm figure uses the same year and client tiers but all regions, so the Region filter narrows the list without moving the benchmark. **Flag:** "Behind firm" at −1.5 pts or worse, "Ahead of firm" at +1.5 pts or better, otherwise "In line". In 2024, advisors range from −2.9 to +1.8 pts, so the flag picks out two behind and three ahead. The fee-rate gap is also shown, but not flagged, because it mostly reflects each advisor's client-tier mix: in 2024 Retail AUM yields 82.8 bps and UHNW 36.1 bps (Fee Yield, Assignment 6), so an advisor with more Retail clients shows a higher rate without pricing differently.

## 4. Shared state

Filters in the sidebar are drawn by `streamlit_app.py` before `st.navigation(...).run()`, so they appear on every page. Each widget has a `key=` and lives in `st.session_state`, so a choice survives switching pages.

| Filter | Widget | Key | Default | Scope |
|---|---|---|---|---|
| Year | `st.selectbox` | `year` | 2024 (latest) | **All pages** |
| Client tier | `st.multiselect` | `tiers` | all three | **All pages** |
| Region | `st.multiselect` | `regions` | all five | **All pages** |
| Advisor | `st.selectbox` | `advisor` | the largest advisor in the selection | Advisor Explorer |
| Risk profile | `st.multiselect` | `risk_profiles` | all | Client Explorer |
| Ending AUM range | `st.select_slider` on fixed steps ($0, $250K, $500K, $1M … $100M), because most clients hold under $0.5M and a linear slider would squeeze them into one notch | `aum_range` | full range | Client Explorer |
| Exclude suspect returns | `st.checkbox` | `exclude_suspect` | on | Client Explorer |
| Client | `st.selectbox` | `client` | the largest client in the list | Client Explorer |

Every page starts with a caption stating the shared filters, e.g. *"Year: 2024 · Client tier: all · Region: Northeast"*. If a filter leaves no rows (no tier or no region selected, or an empty client list), the page shows `st.warning(...)` and calls `st.stop()`, never a traceback or an empty chart. When Year = 2020 there is no prior year: the cards and title say so, and the waterfall is replaced by an `st.info` message.

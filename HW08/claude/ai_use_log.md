# AI use log: HW8

**Tool:** Claude Code (in VS Code), working in this repository with my earlier assignments as context: the HW06 measure library and reconciliation, the HW07 report, design plan and screenshots, and the ICE 13 data layer. Claude Code wrote the code and documents; I directed the work part by part and made the decisions listed below. Every output was checked by running it: the HW06/HW07 reconciliation, pytest, a headless run of every page in eight filter scenarios (Streamlit `AppTest`), browser screenshots, and a run on the minimum package versions.

## Prompts

### 1. Parts A and B: spec, data layer and metrics

**Prompt:** *"I want you to complete that assignment. You can use all the information from the previous weeks and homeworks."* followed by *"start with Parts A and B"*.

| | |
|---|---|
| **What Claude produced** | `spec.md` (users and questions, a visual-by-visual Power BI → Streamlit map, balances vs. flows, shared state), `wildcat/data.py` and `wildcat/metrics.py`, copied from the ICE 13 module and extended |
| **What I used** | All of it. Every function was checked against **100** reconciled HW06/HW07 values (all years, tiers and regions): 100 of 100 match |
| **What changed** | **Data source.** Claude found that the ICE 13 CSVs are the raw files: `fact_portfolio_snapshot` has no `is_return_suspect` column, so the alpha rule could not be applied. It switched to the HW05 Clean CSVs, the files my A6 and A7 reconciliations used. **Folder name:** I kept `HW08` (my convention) instead of `hw08` |
| **Error caught** | The first spec draft said Retail "pays about 83 bps, UHNW about 36". Checking against HW06 showed those are **Fee Yield** values, not the billed fee rate the sentence was about; corrected to "Retail AUM yields 82.8 bps and UHNW 36.1 bps (Fee Yield)" |

### 2. Part C: the pages

**Prompt:** *"yes, go on to Part C"*

| | |
|---|---|
| **What Claude produced** | `streamlit_app.py` (cached load, shared sidebar with `key=`, `st.navigation`), four pages, `wildcat/ui.py` (shared helpers), the theme |
| **What I used** | All four pages. On-screen values were compared with my Power BI pages: the Growth Overview title and cards match Page 1, and the Client Explorer's top 10 is the same ten UHNW clients, in the same order, as my Page 2 table |
| **What changed** | Four fixes, each found by a check (below). The chart titles were also wrapped and the bar axis padded after a screenshot showed "$1.58…" and "$735.…" cut off |
| **Errors caught** | **(a) Crash:** the Client Explorer stopped with `TypeError: cannot unpack non-iterable int object`. Claude had put the AUM-range default only in session state, but `st.select_slider` decides between one value and a range from its `value` argument. Caught by the headless run of every page. **(b) Wrong sentence:** with Year = 2022 the Advisor Explorer said "Firm AUM **grew -7.0%**". Caught by the 2022 scenario; it now says "fell 7.0%". **(c)** "2 1.5 pts or more slower" and "0 of 1 advisors" read badly; reworded. **(d)** A fragile `r._7` tuple lookup in the chart alt text was replaced before it could break |

### 3. Part D: tests and reconciliation

**Prompt:** *"yes, go on to Part D"*

| | |
|---|---|
| **What Claude produced** | `tests/test_metrics.py`, the page screenshots, `design/side_by_side_growth.png` and its script, the README reconciliation table |
| **What I used** | All of it: 34 tests at first (35 after the review), with cent-level expected values from my A6/A7 reconciliations |
| **What changed** | Claude checked that the tests can fail: it planted two bugs in a copy of `metrics.py`. Summing AUM across months failed 10 tests; letting suspect returns into the alpha weight failed 4. It also checked the README's claim about `conftest.py` by removing the file: `ModuleNotFoundError: No module named 'wildcat'` |
| **Error caught** | The first screenshots were blank or showed a traceback. That was not an app bug: Chrome's `--screenshot` mode does not wait for Streamlit, and the running server still had an old copy of `wildcat/ui.py` (Streamlit reloads page scripts, not imported modules). Restarting the server and using Playwright fixed the screenshots |

### 4. Part E: deployment

**Prompt:** *"Part E first"* (before Part F). Then, when asked whether to commit and push: *"Commit and push. The message should give an overview of what was completed."*

| | |
|---|---|
| **What Claude produced** | Theme copied to the repository root, the README deployment section, commit `9bb8bd2b` pushed to `main`. I deployed on Community Cloud: https://mis3060-bi-ai-hw08app.streamlit.app/ |
| **What I used** | All of it. Claude then opened the deployed app in a fresh, signed-out browser: all four pages load, 0 errors |
| **Error caught (the main one)** | **`requirements.txt` said `streamlit>=1.50`**, copied from the assignment, but the code Claude wrote needs newer features. Claude installed exactly Streamlit 1.50 and ran every page: they failed with `metric() got an unexpected keyword argument 'delta_arrow'`. Checking the Streamlit releases showed `st.plotly_chart(alt=...)` first appears in 1.65. With exactly `streamlit 1.65.0`, `pandas 2.2.3`, `plotly 5.20.0`, every page and every test passes, so the file now says `streamlit>=1.65` and `pandas>=2.2`. The old minimum would have let an older environment install a version on which the app crashes |

### 5. Part F: the summary for the managing director

**Prompt:** the verified 2024 values and the instruction to write 120–150 words for the MD, using only those values. The prompt and Claude's draft are verbatim in [summary_draft.md](summary_draft.md).

| | |
|---|---|
| **What I used** | The structure and most sentences of the draft |
| **What changed** | 1. **"So this year's split is clean"** overclaimed: 2024 has no joiners or leavers, but Market Change still includes fees and cash effects. The sentence now says only that Market Change is a residual including them. 2. **The two advisors behind the firm are named** (Cynthia Diaz, Jill Rhodes), because the MD asked how *each advisor* is doing. 3. **A client sentence was added** (890 of 2,151 clients with reliable returns beat their benchmark by 2 points or more), because the request covers clients too. 4. **Removed "Retail, with 4% of assets"**: correct (4.19%), but it was a number the prompt had not supplied, and it was not needed |
| **Check** | `claude/audit_summary.py` recomputes all 21 numbers and names in the final text from `metrics.py` and checks the word count: 21 of 21 match, 135 words |

## Claude Code review of the whole `HW08/` folder

**Prompt:** review the whole folder for correctness of balances vs. flows, caching, empty states and deployment readiness. As in HW07, Claude Code reviewed code it had written in the same session, so I asked it to *measure* each suspicion rather than reason about it.

| # | Area | Finding | Decision |
|---|---|---|---|
| 1 | **Balances vs. flows** | The Client Explorer lists each client at their **own** last snapshot of the year. In 2023, 162 clients left during the year, so the list included $358.7M of balances that are not in Ending AUM: the list added up to **$11.00B and 2,487 clients**, while the Ending AUM card showed **$10.64B** (2,325 clients at year end). This is the SUMX trap from my Assignment 6 Part C(a). The Advisor Explorer's "top 10 hold X% of the book" had the same flaw | **Fixed.** `client_year_summary()` now adds `active_at_year_end` and a **Status** column ("Left after Aug 2023"); the Client Explorer explains the gap under its KPIs; the advisor top 10 uses only clients still on the book. New test `test_departed_clients_are_not_in_ending_aum`: the 2,325 active clients add up to exactly $10,644,971,737.00 |
| 2 | **Empty states / filters** | The AUM-range slider stopped at $100M, so any client above $100M would silently disappear from the list (today's largest is $82.4M) | **Fixed.** The top step is now "No limit" |
| 3 | **Correctness of a card** | "Suspect returns excluded: 174 clients" counted every client with a suspect month, including clients already removed by the risk-profile and AUM filters | **Fixed.** The card ("Left out: suspect returns") now counts only clients that match the other filters |
| 4 | **Deployment readiness** | `streamlit>=1.50` was below what the code needs (prompt 4) | **Fixed** before deployment: `streamlit>=1.65`, `pandas>=2.2`, verified on exactly those versions |
| 5 | **Caching** | `@st.cache_data` returns a copy of the cached tables on every rerun (measured: 0.10 s), and each session keeps the 29 MB client table in `st.session_state` | **Won't fix.** The assignment asks for `@st.cache_data`, the cost is small, and `st.cache_resource` would hand every user the same mutable DataFrame. At about 30 MB per session, Community Cloud's memory allows far more users than this app will have |
| 6 | **Display precision** | Avg AUM per Client shows `$5.5M`; the Power BI card showed `$5.48M` | **Won't fix.** `money()` uses one rule (2 decimals for billions, 1 for millions) that the tests pin; the full value is in the test and the README |
| 7 | **Deployment readiness** | The theme exists twice (`HW08/.streamlit/` and the repository root) and the copies can drift apart | **Won't fix.** Community Cloud reads only the root copy, and local runs from `HW08/` read only the local one. Both files say so in a comment |
| 8 | **Shared state** | Page-specific filters (advisor, risk profile, AUM range, client) reset when you switch pages | **Won't fix.** Streamlit removes the state of widgets that are not drawn; the shared sidebar filters, which matter across pages, persist. Listed in the README's known limitations |

After the fixes: 35 tests pass, every page runs in all eight filter scenarios (now including 2023, the year with departures), and the summary audit passes.

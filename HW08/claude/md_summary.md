# 2024 summary for the managing director

*AI-assisted and audited. Drafted by Claude from my verified 2024 values, then audited and edited. Every number is recomputed from `wildcat/metrics.py` by `claude/audit_summary.py` and traces to a test or a reconciliation row below. Claude's original draft and the edits are in `claude/summary_draft.md` and `claude/ai_use_log.md`.*

## Summary

> Wildcat Capital's AUM rose $2.08B in 2024 (+19.6%), from $10.64B to $12.73B. Markets drove almost all of it: Market Change added $2.01B (96% of the increase), while net new money added $77.5M (4%), an organic growth rate of 0.73%. UHNW clients produced 76% of the growth but only $8.1M of new money. Retail brought in $44.2M, 57% of firm net flows, and is the only tier beating its benchmarks (alpha +2.40%); the firm's AUM-weighted alpha of +1.45% is in line. Of 25 advisors, three grew at least 1.5 points faster than the firm; Cynthia Diaz and Jill Rhodes grew at least 1.5 points slower. Of 2,151 clients with reliable returns, 890 beat their benchmark by 2 points or more. Market Change is a residual that also includes fees and other cash effects.

## Audit table

| # | Number | Metric function | Test or reconciliation row |
|---|---|---|---|
| 1 | AUM rose **$2.08B** | `growth_split` → `aum_change` | `test_2024_growth_split`; A6 Ending AUM − Ending AUM LY \| year=2024 = $2,084,600,341.86 |
| 2 | **+19.6%** | `growth_split` → `aum_yoy` | `test_2024_growth_split`; A6 AUM YoY % \| year=2024 = 19.583% |
| 3 | from **$10.64B** | `growth_split` → `ending_aum_ly` | `test_2024_growth_split`; A6 Ending AUM LY \| year=2024 = $10,644,971,737.00 |
| 4 | to **$12.73B** | `ending_aum` | `test_2024_firm_kpis`; A6 Ending AUM \| year=2024; Part D table row 1 |
| 5 | Market Change **$2.01B** | `growth_split` → `market_change` | `test_2024_growth_split`; A7 Market Change \| year=2024 = $2,007,087,286.60; Part D row 3 |
| 6 | **96%** of the increase | `market_change ÷ aum_change` | derived from rows 1 and 5: 96.3% |
| 7 | net new money **$77.5M** | `net_flows` | `test_2024_firm_kpis`; A7 Net Flows \| year=2024 = $77,513,055.26; Part D row 2 |
| 8 | **4%** | `net_flows ÷ aum_change` | derived from rows 1 and 7: 3.7% |
| 9 | organic growth **0.73%** | `growth_split` → `organic_growth` | `test_2024_growth_split`; A6 Organic Growth Rate \| year=2024 = 0.7282%; Part D row 4 |
| 10 | UHNW **76%** of the growth | `growth_split` (UHNW) | `test_2024_segment_uhnw`; derived: $1,580,576,488.73 ÷ $2,084,600,341.86 = 75.8% |
| 11 | UHNW **$8.1M** of new money | `growth_split` (UHNW) → `net_flows` | `test_2024_segment_uhnw`; A7 Net Flows \| tier=UHNW = $8,101,601.39 |
| 12 | Retail **$44.2M** | `growth_split` (Retail) → `net_flows` | A7 Net Flows \| tier=Retail = $44,184,047.61 |
| 13 | **57%** of firm net flows | `net_flows` (Retail) ÷ firm | derived from rows 7 and 12: 57.0% |
| 14 | Retail alpha **+2.40%**, the only tier beating its benchmarks | `weighted_alpha`, `alpha_signal` | `test_alpha_excludes_suspect_returns`; A6 AUM-Weighted Alpha \| tier=Retail = 2.404% "Outperforming"; HNW 1.399% and UHNW 1.410% "In line" |
| 15 | firm alpha **+1.45%**, in line | `weighted_alpha`, `alpha_signal` | `test_2024_balances_and_rates`; A6 AUM-Weighted Alpha \| year=2024 = 1.448% "In line" |
| 16 | **25** advisors, **three** ahead, **Cynthia Diaz** and **Jill Rhodes** behind | `growth_split` per advisor, `growth_gap_flag` | `test_growth_gap_flag`; Advisor Explorer, 2024 defaults: Craig Ramirez +1.82, Robert Johnson +1.74, Janet Williams +1.54, Jill Rhodes −1.95, Cynthia Diaz −2.95 pts |
| 17 | **890** of **2,151** clients beat their benchmark by 2 points or more | `client_year_summary` → `alpha_signal` | Client Explorer headline and "Clients listed", 2024 defaults (suspect returns excluded) |
| 18 | Market Change is a residual | `growth_split` definition | About page, Data limitations; `HW07/data/README.md` |

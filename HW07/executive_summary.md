# Executive summary: Where did 2024 growth come from?

**To:** Managing Director, Wildcat Capital · **Data:** verified 2024 values (`reports/kpi_reconciliation.csv`, 51 of 51 rows reconciled)

## 2024 AUM growth came from markets, not new money

Wildcat Capital's AUM grew $2.08bn in 2024 (+19.6%), from $10.64bn to $12.73bn. Markets drove almost all of it: Market Change added $2.01bn (96% of the increase), while net new money added only $77.5M (4%), an organic growth rate of 0.73%.

UHNW clients drove the growth: their AUM rose $1.58bn, 76% of the firm's increase, almost all from markets (net flows of $8.1M, 0.10% organic growth). New money came mostly from Retail, which brought in $44.2M, 57% of firm net flows and 9.87% organic growth, while holding only 4.2% of assets. HNW added $25.2M.

By region, Northeast led with $735M of growth (35%), followed by Mid-Atlantic with $621M. Net new money was under 5% of growth in every region. UHNW's AUM-weighted alpha of +1.41% is in line with its benchmarks, so its gain reflects the market rather than outperformance.

**Limitation:** Market Change is a residual. It includes fees, dividends and other cash effects as well as investment returns. In 2021–2023 it also absorbed AUM from clients who joined or left without a recorded deposit or withdrawal; 2024 had no such clients, so this year's split is not affected by that.

*(Body: 189 words.)*

## Audit table

Each number traces to the measure on the dashboard and the reconciliation row(s) in `reports/kpi_reconciliation.csv` (format `measure | slice`; all slices are 2024). "Derived" means calculated from reconciled rows; the calculation is shown. The status column compares each number with the reconciled value.

| # | Number / claim in the summary | Measure (dashboard) | Reconciliation row(s) and calculation | Status |
|---|---|---|---|---|
| 1 | AUM grew **$2.08bn** | `AUM Change` (waterfall total − start) | Ending AUM \| year=2024 $12,729,572,078.86 − Ending AUM LY \| year=2024 $10,644,971,737.00 = $2,084,600,341.86 | Correct |
| 2 | **+19.6%** | `AUM YoY %` (Ending AUM card reference label) | AUM YoY % \| year=2024 = 19.5830% | Correct |
| 3 | from **$10.64bn** | `Ending AUM LY` | Ending AUM LY \| year=2024 = $10,644,971,737.00 | Correct |
| 4 | to **$12.73bn** | `Ending AUM` (card) | Ending AUM \| year=2024 = $12,729,572,078.86 | Correct |
| 5 | Market Change added **$2.01bn** | `Market Change` (card) | Market Change \| year=2024 = $2,007,087,286.60 | Correct |
| 6 | **96%** of the increase | `Market Share of Growth` (card reference label 96.3%) | $2,007,087,286.60 ÷ $2,084,600,341.86 = 96.28% | Correct. Claude wrote 96.3%; I rounded to 96% to match the dashboard title |
| 7 | net new money **$77.5M** | `Net Flows` (card) | Net Flows \| year=2024 = $77,513,055.26 | Correct |
| 8 | **4%** | `Flow Share of Growth` (card reference label 3.7%) | $77,513,055.26 ÷ $2,084,600,341.86 = 3.72% | Correct (rounded to match the title) |
| 9 | organic growth rate **0.73%** | `Organic Growth Rate` (card) | Organic Growth Rate \| year=2024 = 0.7282% | Correct |
| 10 | UHNW AUM rose **$1.58bn** | `AUM Change` by tier (tier bar total $1,581M) | Ending AUM \| tier=UHNW $9,647,598,426.64 − Ending AUM LY \| tier=UHNW $8,067,021,937.91 = $1,580,576,488.73 | Correct |
| 11 | **76%** of the firm's increase | `Title Tier Split` ("UHNW drove 76%") | $1,580,576,488.73 ÷ $2,084,600,341.86 = 75.82% | **Corrected:** Claude's draft gave UHNW's share of the *market* gain (78.3%). I changed it to the share of *total growth* (76%), which is what the tier chart's title says, so the summary and the dashboard agree |
| 12 | almost all from markets; net flows **$8.1M** | `Net Flows` by tier | Net Flows \| tier=UHNW = $8,101,601.39 (Market Change \| tier=UHNW = $1,572,474,887.34, 99.5% of UHNW growth) | Correct |
| 13 | **0.10%** organic growth (UHNW) | `Organic Growth Rate` by tier (tooltip) | Organic Growth Rate \| tier=UHNW = 0.1004% | Correct |
| 14 | Retail brought in **$44.2M** | `Net Flows` by tier | Net Flows \| tier=Retail = $44,184,047.61 | Correct |
| 15 | **57%** of firm net flows | derived | $44,184,047.61 ÷ Net Flows \| year=2024 $77,513,055.26 = 57.00% | Correct |
| 16 | **9.87%** organic growth (Retail) | `Organic Growth Rate` by tier (tooltip) | Organic Growth Rate \| tier=Retail = 9.8670% | Correct |
| 17 | holding only **4.2%** of assets | derived | Ending AUM \| tier=Retail $533,452,497.89 ÷ Ending AUM \| year=2024 $12,729,572,078.86 = 4.19% | Correct |
| 18 | HNW added **$25.2M** | `Net Flows` by tier | Net Flows \| tier=HNW = $25,227,406.26 | Correct |
| 19 | Northeast led with **$735M** | `AUM Change` by region (region bar total $735M) | Ending AUM \| region=Northeast $4,530,738,631.38 − Ending AUM LY \| region=Northeast $3,795,456,741.84 = $735,281,889.54 | Correct. Claude's draft ranked regions by market gain and net flows; I used total growth, as the region chart does |
| 20 | **35%** | `Title Region Split` ("Northeast led with 35%") | $735,281,889.54 ÷ $2,084,600,341.86 = 35.27% | Correct |
| 21 | Mid-Atlantic **$621M** | `AUM Change` by region (bar total $621M) | Ending AUM \| region=Mid-Atlantic $3,763,923,872.00 − Ending AUM LY $3,142,940,677.46 = $620,983,194.54 | Correct |
| 22 | net new money **under 5%** of growth in every region | `Subtitle Region Split` / `Flow Share of Growth` | Net Flows ÷ AUM change per region: Northeast 4.38%, Mid-Atlantic 3.57%, Southeast 3.38%, Midwest 2.98%, West 2.65% (Net Flows, Ending AUM and Ending AUM LY \| region=… rows) | Correct |
| 23 | UHNW alpha **+1.41%**, in line | `AUM-Weighted Alpha`, `Alpha Signal` (Page 2 card) | AUM-Weighted Alpha \| tier=UHNW = 1.4097%; Alpha Signal \| tier=UHNW = "In line" (band −2% to +2%) | Correct |
| 24 | its gain reflects the market rather than outperformance | interpretation of #12 and #23 | Market Change is 99.5% of UHNW growth, and alpha is inside the In-line band | Correct as an interpretation; kept |
| 25 | Limitation: Market Change is a residual and includes fees, dividends and other cash effects | `Market Change` definition | Definition: (Ending AUM − Ending AUM LY) − Net Flows (`dashboard/hw07_measures.dax`; Page 1 caveat box) | Correct |
| 26 | 2021–2023 joiners/leavers without a deposit or withdrawal; none in 2024 | — (data property, not a measure) | `data/README.md`, from the extract script's data check: 2021 +310 new clients ($1.06bn AUM vs $33.8M deposits), 2022 +343 ($1.13bn vs $52.3M), 2023 175 left ($400.4M vs $26.6M withdrawals), 2024 none | **Corrected/added:** Claude's limitation sentence mentioned "transfers or data errors" in general. I replaced that with the specific, checked cause and the fact that 2024 is not affected |

## Claude's draft and what I changed

**How the draft was made:** a fresh Claude agent, started from Claude Code, received only the pasted verified values above, the measure definitions and the question. It had no screenshots and no tools. It returned a 171-word draft and a table showing how it derived each number.

**Claude's draft (verbatim):**

> **2024 AUM Growth: Markets, Not New Money**
>
> Wildcat Capital's AUM grew 19.6% in 2024, from $10.64B to $12.73B, a $2.08B increase. Markets drove almost all of it: Market Change added $2.01B (96.3% of the increase), while Net Flows added only $77.5M (3.7%), an organic growth rate of 0.73%.
>
> UHNW clients, 75.8% of ending AUM, produced $1.57B (78.3%) of the market gain but only $8.1M of net new money (0.10% organic growth). New money came mainly from Retail: $44.2M, 57.0% of firm net flows and 9.87% organic growth, though Retail holds just 4.2% of assets. HNW added $25.2M (32.5%).
>
> Regionally, Northeast and Mid-Atlantic delivered 64.9% of the market gain and 70.2% of net flows; Northeast led organic growth at 0.85%, West trailed at 0.54%.
>
> UHNW alpha of +1.41% falls in the In-line band, so that segment's gain mostly tracked the market rather than outperforming it.
>
> Limitation: Market Change is a residual, so it captures everything not recorded as deposits or withdrawals (investment returns, but also fees, transfers or data errors) and should not be read as pure investment performance.

**Checked:** every number in the draft matches the reconciled values, recalculated in pandas. Claude's own derivation table was correct apart from one point. It recommended changing "78.3%" to **78.4%** because "the exact value is 78.35%". The exact value is 1,572,474,887.34 ÷ 2,007,087,286.60 = **78.346%**, so 78.3% was right and the suggested fix would have introduced an error. Its remark that HNW's 32.5% is "right on the boundary" is wrong for the same reason: the value is 32.546%.

**What I changed:**
1. **Segment shares use total growth, not market gain** (rows 11 and 19). The question asks which segments drove *growth*, and the dashboard titles use share of total growth ("UHNW drove 76%", "Northeast led with 35%"). Two different shares for the same segment would make the MD ask which one is right.
2. **Rounded shares to whole percentages** (96% / 4%), to match the headline title the MD sees first.
3. **Replaced the regional sentence.** "Northeast and Mid-Atlantic delivered 64.9% of the market gain and 70.2% of net flows" is correct, but it combines two regions and two measures. It now gives the ranking by growth and the one fact that answers "markets or new money" by region: new money was under 5% of growth everywhere.
4. **Made the limitation specific.** "Transfers or data errors" became the checked cause (clients joining or leaving without a recorded flow in 2021–2023), plus the statement that 2024 is not affected.
5. **Removed** UHNW's 75.8% share of ending AUM and HNW's 32.5% share of net flows, to stay within 200 words. Both are correct, but neither is needed to answer the question.
6. **Voice:** I changed "$2.08B" to "$2.08bn", the style used on the dashboard, and tightened the wording.

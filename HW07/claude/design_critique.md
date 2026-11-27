# Part E: Design critique with Claude

## Session

- **Who:** a fresh Claude agent, started from Claude Code. It had no access to my files or to this conversation, and it was allowed to open only the two screenshots. The assignment names Claude Desktop; I used a fresh agent the same way as the HW06 measure session.
- **Input:**
  - `dashboard/page1.png`: Growth Drivers, 2024, all risk profiles, no selection
  - `dashboard/page2.png`: Segment Detail after a drill-through on UHNW
  - the audience: the managing director, who reads the top of Page 1 in about 10 seconds, drills only if something stands out, and will not explore
  - the business question
  - the Market Change definition
- **Prompt:** critique both pages against the Week 11 checklist:
  - chart type for data types / number of measures / analysis type
  - sorting
  - one accent and accessible colour
  - bars from zero
  - insight titles
  - data-ink and clutter
  - labels, formats and units
  - layout and reading order
  - whether the page answers the question

  The prompt asked for at least 8 concrete suggestions, the top three changes, and anything that looks wrong or inconsistent.

Claude returned 15 suggestions, a top three, and a list of errors and inconsistencies.

**Claude's top three:**
1. Fix the net-flows encoding on Page 1: one colour per measure, and readable net-flows values.
2. "Make the titles dynamic or remove the slicers."
3. Add the markets-vs-new-money split to Page 2, and shrink the back button.

## Suggestions and decisions

| # | Claude's suggestion (summary) | Decision | Reason |
|---|---|---|---|
| 1 | **Waterfall:** blue means two things. The Ending AUM LY total is blue like the Market Change step, and the two totals have different colours | **Reject** | Correct observation, but a Power BI waterfall colours bars only by sentiment (increase / decrease / total), not by category. The LY start bar is an "increase" because it is the first step. This was documented as a known limitation in the design plan before the critique. A custom stacked-column bridge would fix it, but it would lose the native waterfall and its tooltip. Data labels and the category axis name each bar |
| 2 | **Same measure, same colour across visuals:** Net Flows is blue in the waterfall but grey in the bar charts | **Reject** | Same platform limit as #1. The two bar charts, which carry the split the question asks about, use one consistent encoding, now stated in their subtitles |
| 3 | **Bar charts:** the auto subtitles list hidden tooltip measures and a raw field name (`client_tier`). Replace them with a reading guide | **Accept** | Pure clutter. The new subtitle is a measure: *"Net new money share of growth: UHNW 1% · HNW 6% · Retail 52% · Right-click a tier to drill through"*. My first version also repeated the colour key ("Grey = net new money, blue = market change"); it was cut off at the visual's width, and the legend directly below already gives the key, so I removed it |
| 4 | **Bar charts:** the net-flows segments are unreadable slivers, but the tier title's finding depends on them. Add "% from net flows" per bar | **Adapt** | The aim is right. A per-bar custom label is not available on a stacked bar, so the shares go into the dynamic subtitle from #3 (one line, every tier or region). I kept the absolute stacked bar (the prototype decision in the design plan) and the inside labels, which show the market part of each total |
| 5 | **Titles are hard-coded text that will contradict the Year / Risk profile slicers.** Make them dynamic or remove the slicers | **Reject (wrong claim)** | See *What Claude got wrong*. All three insight titles are DAX measures, and the risk profile is named in the title when it is filtered |
| 6 | **Waterfall:** the only Page 1 visual without an insight title; the "axis starts at $0" subtitle is meta-commentary for a grader | **Accept** | New measure `Title Bridge`: *"Markets added $2.01bn; net new money added $78M"*. For 2022 it reads "Markets removed $778M; net new money added $76M". Subtitle cut to "$ millions. Total = this year's ending AUM." |
| 7 | **Waterfall:** shrink it, and rename "Ending AUM LY" / "Total" to "Dec 2023 AUM" / "Dec 2024 AUM" | **Reject** | The waterfall's last category is always the automatic "Total" and cannot be renamed. Renaming only the first bar would mix styles. Shrinking it would push the bar charts into wasted width; the page grid was set in the wireframe |
| 8 | **KPI cards:** the Ending AUM card is laid out differently (it has a reference label) and Organic Growth Rate needs a definition | **Accept (part)** | All four cards now have a reference label, so they line up: Net Flows 3.7% (flow share of growth), Market Change 96.3% (market share of growth), Organic Growth "net flows ÷ $10.64bn start-of-year AUM". Alt-text measures updated to match. The labels show the measure name as their title (e.g. "Flow Share of Growth 3.7%"); the custom title text written into the report file was not picked up by Power BI. **Rejected part:** "use $bn with 1 decimal on cards". The cards use 2 decimals so they tie to the reconciled values in Part D |
| 9 | **The drill-through is invisible** to an MD who doesn't explore | **Accept** | "Right-click a tier to drill through." is now part of the tier chart's subtitle |
| 10 | **Footnote:** shorten to one line and drop the 2021–2023 caveat as irrelevant to 2024 | **Reject** | The brief requires the Market Change caveat on the page. The Year slicer can show 2021–2023, where that caveat changes the meaning of the number |
| 11 | **Page 2:** the back button is a large solid-blue block that spends the accent on navigation | **Accept** | Neutral light-grey fill with a dark icon. The accent is now used only for data |
| 12 | **Page 2 drops the question:** the MD drills from markets vs. new money and sees neither | **Adapt** | The five cards are fixed by the brief, so no card was replaced. The split is now in the Page 2 subtitle: *"UHNW clients · 2024 · all regions · all risk profiles \| AUM +$1,581M: markets +$1,572M, net new money +$8M"* |
| 13 | **Page 2 line chart:** a $0 baseline is not required for a line and leaves 60% of the panel empty; rotated month labels; legend marker mismatch | **Accept (axis)** | Lines encode position, not length, so the axis now fits the data. The "axis starts at $0" note was removed. Month abbreviations would need a new column, so the labels stay |
| 14 | **Page 2 table:** red/green alpha colours are not colourblind-safe; the Total row's "In line" is meaningless; raw field names; amounts shown to the dollar | **Accept (colours, total)** | `Alpha Font Color` now uses the accent blue (≥ +2%) and orange `#C55A11` (≤ −2%) instead of green/red. Total row off. **Kept:** amounts to the dollar, because the table is the lookup view and those values are the ones reconciled in Part D |
| 15 | **Units:** $bn on cards and titles but $M on axes | **Reject** | Deliberate. Cards and titles use $bn for the headline. All three Page 1 charts use $M, so the $78M flows and the $2,007M market change are on one scale and can be compared |

**Region title (from Claude's error list):** **adapt.** Claude said "3%–4% in every region" was wrong. Its estimate for Midwest was wrong, but it was right that the rounding hid a value below 3% (West, 2.65%). The title now uses one decimal: *"new money was only 2.7%–4.4% of growth in every region"*.

## What Claude got wrong

**Claim (suggestion 5 and top-three item 2):** "the main title ('$2.08bn (+19.6%): 96% … 4%'), 'UHNW drove 76%…' and 'Northeast led with 35%…' read as static text. If the MD picks a risk profile or another year, the titles will contradict the bars."

**Why it is wrong:** all three are DAX measures bound to the titles with fx: `Title Growth Drivers`, `Title Tier Split` and `Title Region Split` (design plan item 6). They recalculate under every filter. Tested in the model:

| Filter | Headline title |
|---|---|
| 2024 | 2024 AUM grew $2.08bn (+19.6%): 96% from markets, 4% from net new money |
| 2022 | 2022 AUM fell $702M (-7.0%): market change -$778M, net new money +$76M |
| 2024, Risk profile = Conservative | 2024 (Conservative) AUM grew $197M (+14.3%): 93% from markets, 7% from net new money |
| 2024, UHNW bar clicked | 2024 UHNW AUM grew $1.58bn (+19.6%): 99% from markets, 1% from net new money |

A screenshot cannot show whether a title is dynamic, so Claude inferred it from how the title reads. The lesson: a critique from screenshots is useful for layout, colour and clutter, but claims about how the report *behaves* need checking in the model.

**A second, smaller error:** Claude estimated Midwest's net flows at "~$1M" (≈1.7% of growth) from the bar labels. The reconciled value is **$1,799,229.70**, which is **3.0%** of Midwest's $60.5M growth (`reports/kpi_reconciliation.csv`, Net Flows / region=Midwest).

## Before and after

The change shown is on Page 1, from suggestions **3, 4, 6, 8 and 9**:
- the bar-chart subtitles are now reading guides with the flow shares and the drill-through hint
- the waterfall has an insight title
- all four cards have reference labels

| Before | After |
|---|---|
| ![Before](before.png) | ![After](after.png) |

The Page 2 changes (#11–#14) can be seen by comparing `dashboard/page2.png` (before) with the drill-through view of the patched file.

## How the changes were made

- **Measures** (in `dashboard/hw07_measures_partE.dax`), applied to the model with `scripts/apply_measures.ps1`:
  - new: `Title Bridge`, `Subtitle Tier Split`, `Subtitle Region Split`, `OGR Basis`
  - updated: `Title Region Split`, `Segment Subtitle`, `Alpha Font Color`, and three alt-text measures
- **Visual settings:** `scripts/partE_patch.py` changes the subtitle and title bindings, the reference labels, the back button fill, the line axis and the table total in the saved report.
- **Backup:** the pre-Part E file is kept as `mis3060-bi-ai/hw07_before_partE.pbix`.
- **Reconciliation:** none of the changes touches a reconciled measure. The Part D reconciliation was rerun afterwards (see README).

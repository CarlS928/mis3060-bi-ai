# Page 1 build guide: Growth Drivers

The model side is already done in the open ICE12 file. Every measure below exists in `_Measures` and has been tested. This guide places the visuals.

> **Note:** this guide records the Page 1 settings as first built. The page was generated from these settings by `scripts/build_page1.py`, then changed after the Part E critique: dynamic waterfall title and bar-chart subtitles, card reference labels, and a one-decimal region title. See `claude/design_critique.md` and `dashboard/hw07_measures_partE.dax` for the final state.

## 0. Before you start

1. **File → Save as → `HW07/dashboard/hw07.pbix`.** From then on you work in hw07.pbix, and ICE12.pbix keeps its saved state.
2. Rename the page: double-click **Page 1** at the bottom and call it **Growth Drivers**.
3. Check the Data pane. `_Measures` should now show the calculator icon, with three new folders (**HW07 Growth**, **HW07 Titles**, **HW07 Alt text**), and there should be a new table called **Bridge**.

### What was changed in the model (through TOM, from Claude Code)

| Change | Why |
|---|---|
| `Market Change` now returns blank when `Ending AUM LY` is blank | It returned $8.08bn for 2020, because with no 2019 the formula subtracted 0. The brief's extract spec leaves 2020 blank. **2024 is unchanged: $2,007,087,286.60** |
| New `AUM Change`, `Flow Share of Growth`, `Market Share of Growth` | Tooltips and sorting for the bar charts |
| New table `Bridge` (Step, Order) and measure `Bridge Value` | The waterfall's category axis. Step is sorted by Order, and Order is hidden |
| New `Title Growth Drivers`, `Title Tier Split`, `Title Region Split` | Dynamic insight titles. The first one is the Claude-assisted formatting measure (design plan item 6) |
| 10 `Alt …` measures | Dynamic alt text (fx) for every visual |
| Format strings on the AUM, flow, % and bps measures | Cards and labels show `$`, `%`, `,` |
| `_Measures[Value]` hidden | So `_Measures` displays as a measure table |

All the DAX is in [hw07_measures.dax](hw07_measures.dax). `scripts/apply_measures.ps1` can re-apply it to any open model; pass the port as a parameter.

**Checked values for 2024 in the model**, which match `data/growth_extract.csv` to the cent:
- Ending AUM: $12,729,572,078.86
- Net Flows: $77,513,055.26
- Market Change: $2,007,087,286.60
- Organic Growth Rate: 0.728%

## 1. Layout (canvas 1920 × 1080)

Set each position under **Format → General → Properties → Size / Position**.

| Visual | X | Y | W | H |
|---|---:|---:|---:|---:|
| Insight title (card) | 16 | 16 | 1190 | 100 |
| Year slicer | 1222 | 16 | 330 | 100 |
| Risk profile slicer | 1568 | 16 | 336 | 100 |
| Card: Ending AUM | 16 | 132 | 460 | 150 |
| Card: Net Flows | 492 | 132 | 460 | 150 |
| Card: Market Change | 968 | 132 | 460 | 150 |
| Card: Organic Growth Rate | 1444 | 132 | 460 | 150 |
| Waterfall | 16 | 298 | 820 | 610 |
| Stacked bar: tier | 852 | 298 | 1052 | 297 |
| Stacked bar: region | 852 | 611 | 1052 | 297 |
| Caveat text box | 16 | 924 | 1888 | 140 |

**Colours** (one accent):
- Market Change: `#1F5FAD` (accent blue)
- Net Flows: `#A7B4C2` (muted blue-grey)
- Totals: `#555555` (grey)

## 2. Slicers

**Year slicer**
1. Add a **Slicer** and drag in `dim_date[year]`.
2. Format → Slicer settings → Options → Style **Dropdown**. Selection → **Single select** On.
3. Select **2024**. If a "(Blank)" item shows, add a visual-level filter on `year`: *is not blank*.
4. Alt text: Format → General → Alt text → **fx** → Field value → `_Measures[Alt Slicer Year]`.

**Risk profile slicer**
1. Add a **Slicer** and drag in `dim_client[risk_profile]`. Set Style **Dropdown**, leave multi-select on, and select nothing (all).
2. Alt text fx → `Alt Slicer Risk`.

## 3. Insight title

1. Add a **Card**. Data: `Title Growth Drivers`.
2. Callout value: font 20–22, bold, left aligned, colour `#222222`. Turn **Category label** Off. Turn the visual's own title Off.
3. Alt text fx → `Alt Title`.

It should read: *2024 AUM grew $2.08bn (+19.6%): 96% from markets, 4% from net new money*.

## 4. KPI cards

Use the **Card** visual for each, with a 14 pt label and a 28–32 pt callout.

| Card | Data | Callout display units / decimals | Reference label | Alt text fx | Shows for 2024 |
|---|---|---|---|---|---|
| Ending AUM | `Ending AUM` | Billions, 2 | `AUM YoY %` (title "vs. prior year") | `Alt Card Ending AUM` | $12.73bn, +19.6% |
| Net Flows | `Net Flows` | Millions, 2 | optional: `Organic Growth Rate` | `Alt Card Net Flows` | $77.51M |
| Market Change | `Market Change` | Billions, 2 | optional | `Alt Card Market Change` | $2.01bn |
| Organic Growth Rate | `Organic Growth Rate` | None (format 0.00%) | optional | `Alt Card Organic Growth` | 0.73% |

**The display units and decimals must be exactly these, or the alt text won't match the card.** The alt-text measures format numbers the same way.

## 5. Waterfall: AUM bridge

1. Add a **Waterfall chart**.
   - Category: `Bridge[Step]`
   - Y-axis: `Bridge Value`
   - Tooltips: `Ending AUM LY`, `Ending AUM`
2. Sort: **⋯ → Sort axis → Step**, then **Sort ascending**. The order becomes Ending AUM LY → Net Flows → Market Change → Total.
3. Format:
   - **Y-axis:** Start = 0 (the axis must start at zero); display units Millions.
   - **Data labels:** On, display units Millions, 0 decimals. The labels then read $10,645M, $78M, $2,007M, and $12,730M on the total.
   - **Columns (sentiment colours):** Increase `#1F5FAD`, Decrease `#C0504D`, Total `#555555`.
   - **Title:** "AUM bridge: where the year's growth came from" (static), or fx → `Title Growth Drivers` if you prefer.
4. The last bar is labelled "Total". The subtitle explains that it equals Ending AUM.
5. Subtitle (Format → Title → Subtitle On): "Total = Ending AUM. Axis starts at $0, so the small net-flows step is to scale."
6. Alt text fx → `Alt Waterfall`.

> **Known limitation, for design plan item 3:** a Power BI waterfall colours bars only by sentiment (increase, decrease, total), not by category. So the Ending AUM LY start bar and Net Flows get the same accent as Market Change. The two bar charts carry the flows-muted / market-accent colours instead.

## 6. Stacked bar: growth by client tier

1. Add a **Stacked bar chart**.
   - Y-axis: `dim_client[client_tier]`
   - X-axis: `Net Flows`, then `Market Change`. Order matters: flows sit next to zero.
   - Tooltips: `AUM Change`, `Flow Share of Growth`, `Organic Growth Rate`
2. Sort: **⋯ → Sort axis → AUM Change**, **Sort descending**. The order becomes UHNW, HNW, Retail.
3. Format:
   - **Bars:** Net Flows `#A7B4C2`, Market Change `#1F5FAD`.
   - **X-axis:** Start = 0 (auto also works for 2024), display units Millions.
   - **Data labels:** On, Millions, 0 decimals. **Total labels:** On.
   - **Legend:** top left.
   - **Title:** fx → Field value → `Title Tier Split`. It reads *UHNW drove 76% of 2024 growth; Retail got the most from new money (52% of its growth)*.
4. Alt text fx → `Alt Tier Split`.
5. In Part C, this visual is the drill-through source for Segment Detail. Nothing to set here.

## 7. Stacked bar: growth by region

Same as section 6, with these differences:
- Y-axis: `dim_advisor[region]`
- Title fx: `Title Region Split`. It reads *Northeast led with 35% of 2024 growth; new money was only 3%–4% of growth in every region*.
- Alt text fx: `Alt Region Split`
- Sort by `AUM Change` descending: Northeast, Mid-Atlantic, Southeast, West, Midwest.

## 8. Caveat text box

**Insert → Text box.** Use 11–12 pt grey `#555555` and a pale background `#FFF8E6`. Text:

> **About Market Change.** Market Change = (Ending AUM − Ending AUM LY) − Net Flows: the part of the year's AUM change not explained by net new money. It includes investment performance *and* fees, dividends and other cash effects, so it is not pure market return. In 2021–2023 it also absorbs AUM from clients who joined or left without a matching deposit or withdrawal record. 2024 had no joiners or leavers.

Alt text (static, because the text never changes): "Note explaining that Market Change is total AUM change minus net flows, includes fees and other cash effects, and in 2021 to 2023 also includes AUM from clients who joined or left."

## 9. Edited interactions

1. Select the **tier** chart → **Format** ribbon → **Edit interactions**. On the region chart, the waterfall and the four cards, click the **Filter** icon (not Highlight). Leave the slicers alone.
2. Select the **region** chart and do the same for the tier chart, the waterfall and the four cards.
3. Turn Edit interactions off.

Clicking UHNW then updates the cards, the waterfall and the region split for UHNW only, and the title card follows. Write these edits down for the Part D filter audit.

## 10. Final checks, then save

- [ ] Year slicer shows **2024**; risk profile shows **All**.
- [ ] No visual-, page- or report-level filters except the optional *year is not blank* on the year slicer (Filters pane).
- [ ] Every visual has alt text. Spot-check two by hovering in reading view, or use the **Selection** pane.
- [ ] Switch the year to 2022 and confirm the title reads *2022 AUM fell $702M (-7.0%): market change -$778M, net new money +$76M*. Then **set it back to 2024**.
- [ ] Save `dashboard/hw07.pbix`, then take the `dashboard/page1.png` screenshot with the slicers and filter pane visible.

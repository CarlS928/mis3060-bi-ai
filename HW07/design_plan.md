# HW7 Design Plan: Where Did 2024 Growth Come From?

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director. They know the business but will not explore the report: they read the top of Page 1 and drill into a segment only if something stands out.
- **Question:** Where did 2024 AUM growth come from (markets or new money), and which client segments and regions drove it?
- **The 10-second takeaway:** *AUM grew $2.08bn (+19.6%) in 2024, and 96% of it came from markets. Net new money added only $78M, a 0.7% organic growth rate. Growth was concentrated in UHNW, and Retail is the only tier where new money was a large share (about half).*

Numbers are from `data/growth_extract.csv`. They are reconciled to Power BI in Part D.

## 2. Wireframes

| Page | File |
|---|---|
| Page 1: Growth Drivers | [design/wireframe_page1.png](design/wireframe_page1.png) |
| Page 2: Segment Detail (drill-through) | [design/wireframe_page2.png](design/wireframe_page2.png) |

![Page 1 wireframe](design/wireframe_page1.png)
![Page 2 wireframe](design/wireframe_page2.png)

Each box is labelled with its visual type, its fields and measures, and the question it answers. The images are drawn by `design/make_design_images.py`.

## 3. Visual choices (Week 11 reasoning)

The Week 11 approach chooses a visual from three things: the **data types** (categorical vs. quantitative), the **number of measures**, and the **analysis type** (KPI, comparison, composition, trend, ranking).

### Page 1: Growth Drivers

| # | Visual | Data types | Measures | Analysis | Why this visual |
|---|---|---|---|---|---|
| 1 | Dynamic insight title (card or text box driven by a measure) | text | 1 text measure | headline | States the answer, so the title is an insight, not a label. It updates with the year slicer |
| 2 | Slicer: `dim_date[year]` | categorical (ordinal) | — | filter | Dropdown, single select, saved on 2024. Single select because every measure on the page is year-over-year |
| 3 | Slicer: `dim_client[risk_profile]` | categorical | — | filter | Second slicer. It does not repeat a dimension already on the page, so it cannot hide a bar on visuals 9 or 10 |
| 4–7 | Cards: Ending AUM (reference label AUM YoY %), Net Flows, Market Change, Organic Growth Rate | quantitative, one value each | 1 each (+1 comparison) | KPI | A single number needs no axis. Cards are the fastest read, and the comparison label gives context without a second visual |
| 8 | **Waterfall**: Ending AUM LY → + Net Flows → + Market Change → Ending AUM (total) | 1 categorical (bridge step) × 1 quantitative | 1 (`[Bridge Value]`) | composition of a change | A waterfall is the standard visual for "how did we get from A to B". The axis starts at $0, so the $78M flows bar is drawn honestly small next to $2.01bn of market change. That small bar *is* the finding |
| 9 | **Stacked bar**: growth by `dim_client[client_tier]`, Net Flows + Market Change | 1 categorical (3 values) × 2 quantitative | 2 | composition + comparison across categories | Horizontal bars because the category labels are text. Stacked because the two parts add to the tier's total growth. Sorted by total growth, descending. The tooltip adds Organic Growth Rate and flow share, which give the relative view without a second chart |
| 10 | **Stacked bar**: growth by `dim_advisor[region]`, same two measures | 1 categorical (5 values) × 2 quantitative | 2 | composition + comparison | Same encoding as visual 9, so the reader learns it once. Sorted by total growth, descending |
| 11 | Caveat text box | text | — | context | Required. Explains what Market Change contains and what it does not |

**Colour:** one accent. Market Change uses the accent blue, because the main finding is about markets. Net Flows uses a muted blue-grey. The two bar charts use the same two colours. The waterfall is the exception: Power BI colours waterfall bars only by sentiment (increase, decrease, total), not by step. It uses the accent for increases, grey for the total, and data labels to tell the steps apart. Blue and grey differ in lightness as well as hue, so the split still reads in greyscale and for colour-blind readers.

### Page 2: Segment Detail

| # | Visual | Data types | Measures | Analysis | Why |
|---|---|---|---|---|---|
| 1 | Back button | — | — | navigation | Created automatically with the drill-through |
| 2 | Dynamic subtitle (card) | text | 1 text measure | context | Names the segment, year and region filter (`SELECTEDVALUE`), so the reader always knows what they are looking at |
| 3–7 | Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha (reference label Alpha Signal) | quantitative, one value each | 1 each | KPI | One number each. Alpha Signal is text, so it goes in the reference label, not in a card of its own |
| 8 | **Line chart**: Ending AUM by month (`dim_date[month_name]`, sorted by month), with Ending AUM LY as a dashed grey line | time (ordered months) × quantitative | 2 | trend | A line is the visual for change over ordered time. The LY line gives the year-over-year comparison in the same frame |
| 9 | **Table**: top 10 clients by Ending AUM (client_id, name, region), with AUM YoY %, AUM-Weighted Alpha and Alpha Signal | categorical (client) × several quantitative | 3 + 1 text | ranking + lookup | The reader needs exact values and names, so a table fits better than a chart. A visual-level Top N filter (10 by `[Ending AUM]`) limits it. Data bars on Ending AUM show the ranking; a field-value colour rule on Alpha and Signal (measure `Alpha Font Color`; same thresholds as Alpha Signal) highlights performance. The rule was green/red in the first build; after the Part E critique it is accent blue (≥ +2%) and orange (≤ −2%), which is colourblind-safe |

### Supporting DAX planned for Page 1 visual 8 and Page 2 visual 2

*Planning sketch. The built versions are in `dashboard/hw07_measures*.dax`. `Segment Subtitle` was extended to name the risk profile and, after Part E, the markets vs. new money split.*

```DAX
-- Disconnected table for the waterfall's category axis (Modeling > New table)
Bridge =
DATATABLE (
    "Step", STRING, "Order", INTEGER,
    { { "Ending AUM LY", 1 }, { "Net Flows", 2 }, { "Market Change", 3 } }
)
-- Sort Bridge[Step] by Bridge[Order]

Bridge Value =
SWITCH (
    SELECTEDVALUE ( Bridge[Step] ),
    "Ending AUM LY", [Ending AUM LY],
    "Net Flows",     [Net Flows],
    "Market Change", [Market Change]
)
-- The waterfall's Total bar = LY + flows + market = Ending AUM

Segment Subtitle =
VAR _tier   = SELECTEDVALUE ( dim_client[client_tier], "All tiers" )
VAR _year   = SELECTEDVALUE ( dim_date[year], "All years" )
VAR _region = SELECTEDVALUE ( dim_advisor[region], "all regions" )
RETURN _tier & " clients · " & _year & " · " & _region
```

## 4. Interaction plan

| Element | Plan |
|---|---|
| **Slicers** | `dim_date[year]`: dropdown, single select, saved on **2024**. `dim_client[risk_profile]`: dropdown, multi-select, saved on All. Both filter every visual on Page 1 and carry to Page 2 through Keep all filters |
| **Edited interactions** | Clicking a bar in the tier chart (9) or the region chart (10) **filters** (not highlights) the other bar chart, the waterfall (8) and the cards (4–7). Highlight on a stacked bar shows a faint full bar behind the selection, which is hard to read when the flows segment is this small. All other interactions keep the default. Every edit will be listed in the Part D filter audit |
| **Drill-through** | Page 2 is a drill-through page on `dim_client[client_tier]` with **Keep all filters = On**, so the year, the risk profile and any region selection carry over. Path: right-click a tier bar on visual 9 → Drill through → Segment Detail. The back button returns to Page 1. Optional: also add `dim_advisor[region]` to the drill-through well, so a right-click on the region chart works too. Page 2 is hidden from the page tabs, because it only makes sense with a tier selected |
| **Tooltips** | Visuals 9 and 10: AUM Change, Flow Share of Growth and Organic Growth Rate (AUM Change is also the sort key). Visual 8: Ending AUM LY and Ending AUM. All are default tooltips with extra fields; no report-page tooltip is needed |
| **Filters** | No hidden page-level or report-level filters. The only visual-level filter is Top N = 10 on the Page 2 table |

## 5. Prototype with Claude

### Extract

`scripts/00_make_extract.py` builds `data/growth_extract.csv`: 75 rows at the year × client tier × region grain, built with pandas from `../HW05/`. Each column is labelled balance or flow in [data/README.md](data/README.md). What Claude Code flagged in the script, and what changed, is in [README.md](README.md#claude-code-review-00_make_extractpy).

### Options

Four options for the 2024 flows-vs-market split. Each one can be built in Power BI Desktop. The images are in `design/prototypes/`.

| Option | Image | Power BI visual |
|---|---|---|
| A: Waterfall, firm level | ![A](design/prototypes/option_a_waterfall.png) | Waterfall chart |
| B: Stacked bar ($) by tier | ![B](design/prototypes/option_b_stacked_bar_tier.png) | Stacked bar chart |
| C: 100% stacked bar by tier | ![C](design/prototypes/option_c_100pct_stacked_tier.png) | 100% stacked bar chart |
| D: Clustered bar by region | ![D](design/prototypes/option_d_clustered_bar_region.png) | Clustered bar chart |

### Comparison in Week 11 terms

| Option | Analysis type it serves | Strength | Weakness |
|---|---|---|---|
| A Waterfall | composition of a change | Answers the headline question directly: start, two drivers, end. The axis starts at $0 | One level only; it cannot compare segments |
| B Stacked bar ($) | composition + comparison | Shows *where* growth came from (UHNW $1.58bn vs Retail $86M) and the split inside each tier | Flows are thin slivers for UHNW and HNW. The reader needs labels or a tooltip for flow share |
| C 100% stacked | composition (shares only) | Makes the Retail story obvious: 52% of its growth was new money | Hides magnitude. Retail looks as important as UHNW, although its growth is 1/18th of UHNW's. Misleading for an MD deciding where growth came from |
| D Clustered bar | comparison of two measures | Easy to compare flows vs. market within a region | Does not show total growth per region, which is the "which region drove it" part of the question. The two bars are hard to compare across very different scales |

### Decision

**Build A for the firm-level split (Page 1, visual 8), and B for both tier and region (visuals 9 and 10).**

Together they answer both halves of the question. A shows *markets vs. new money* and B shows *which segments*. B keeps magnitude honest; I reject C because it equalises a $86M segment with a $1.58bn one. The relative insight C shows well (Retail is about half flows) goes into B's tooltip and data labels instead. D is rejected because it never shows the total that the question asks about.

### What Claude got wrong

The prototypes were drafted in a Claude session working from the CSV and its README. Claude's errors, and how each was caught:

1. **Garbled labels in Option B.** The first render showed "1.58*bn*(*flows*8M)" in italics. Each label contained two `$` signs, and the plotting library read the text between them as a math formula. I caught it by looking at the image, and the dollar signs were escaped.
2. **Misleading tick labels.** The axis in Option B was formatted to one decimal, so $0.25bn and $0.75bn ticks showed as "$0.2bn" and "$0.8bn". Fixed with $0.5bn tick steps.
3. **A waterfall that would not answer the question.** The first wireframe spec for the waterfall had only two steps (Net Flows, Market Change), so Power BI would draw a bridge from $0 to $2.08bn of *change* rather than from 2023 AUM to 2024 AUM. Fixed by adding `Ending AUM LY` as the first step, so the Total bar equals Ending AUM.
4. **Balances across years (checked, not made).** No prototype sums `ending_aum` across years; every option uses the 2024 rows only. The data README warns that `ending_aum` and `ending_aum_ly` are balances that cannot be added across years. The trap is real: summed over all five years, `ending_aum` comes to $50.8bn, four times the actual $12.73bn.
5. **Market Change is not pure performance.** The prototype titles call it "markets". The extract shows that in 2021–2023 Market Change also absorbs new-client and departed-client AUM that never appears as deposits or withdrawals (see `data/README.md`). 2024 is not affected, but the caveat on Page 1 must say so, and no visual should compare Market Change across years without it.

## 6. Claude-assisted formatting measure: `Title Growth Drivers`

**What it does:** the insight title on Page 1 (visual 1, a card). It states the answer for whatever year is selected. It is also reused as the alt text of the title card (`Alt Title`). `Title Tier Split` and `Title Region Split` use the same approach for the two bar-chart titles (Format → Title → fx).

**Prompt:** write a DAX measure for a dynamic insight title that says how much AUM grew in the selected year and what share came from markets vs. net new money, using `[Ending AUM]`, `[Ending AUM LY]`, `[Market Change]` and `[Net Flows]`.

**Session:** the draft was written in a Claude Code session that was connected to the open model, not in Claude Desktop. Claude tested the draft with DAX queries against the model before any of it went into the report. The tests are below.

### Claude's draft

```DAX
Title Draft =
VAR _year = SELECTEDVALUE ( dim_date[year] )
VAR _change = [Ending AUM] - [Ending AUM LY]
VAR _mktShare = DIVIDE ( [Market Change], _change )
RETURN
    _year & " AUM grew " & FORMAT ( _change, "$#,0.00,,,""bn""" )
        & " — " & FORMAT ( _mktShare, "0%" ) & " from markets, "
        & FORMAT ( 1 - _mktShare, "0%" ) & " from net new money"
```

### Testing the draft (DAX query, one row per year)

| Year | Draft output | Problem |
|---|---|---|
| 2024 | 2024 AUM grew **$2,084,600,341.86bn** — 96% from markets, 4% from net new money | DAX `FORMAT` ignores the `,,,` scaling inside this pattern, so the number is not in billions but still says "bn" |
| 2022 | 2022 AUM **grew -$702,142,662.58bn** — **111%** from markets, **-11%** from net new money | AUM fell, but the title says "grew". Shares of a negative change are meaningless |
| 2020 | 2020 AUM grew $8,130,190,789.37bn — 99% from markets… | No prior year exists, so the change is the whole balance. This also exposed that the base `Market Change` measure returned $8.08bn for 2020 instead of blank |
| none selected | " AUM grew  —  from markets, 100% from net new money" | Blank year produces broken text |

### Final DAX

```DAX
Title Growth Drivers =
VAR _year = SELECTEDVALUE ( dim_date[year] )
VAR _chg = [AUM Change]                       -- blank when there is no prior year
VAR _mkt = [Market Change]
VAR _flow = [Net Flows]
VAR _yoy = FORMAT ( [AUM YoY %], "+0.0%;-0.0%" )
VAR _chgTxt = IF ( ABS ( _chg ) >= 1e9, FORMAT ( ABS ( _chg ) / 1e9, "$#,0.00" ) & "bn", FORMAT ( ABS ( _chg ) / 1e6, "$#,0" ) & "M" )
VAR _mktTxt = IF ( ABS ( _mkt ) >= 1e9, FORMAT ( _mkt / 1e9, "+$#,0.00;-$#,0.00" ) & "bn", FORMAT ( _mkt / 1e6, "+$#,0;-$#,0" ) & "M" )
VAR _flowTxt = IF ( ABS ( _flow ) >= 1e9, FORMAT ( _flow / 1e9, "+$#,0.00;-$#,0.00" ) & "bn", FORMAT ( _flow / 1e6, "+$#,0;-$#,0" ) & "M" )
RETURN
    SWITCH (
        TRUE (),
        ISBLANK ( _year ), "Select one year to see where AUM growth came from",
        ISBLANK ( _chg ), _year & " is the first year of data: there is no prior year to compare",
        _chg > 0 && _mkt >= 0 && _flow >= 0,
            _year & " AUM grew " & _chgTxt & " (" & _yoy & "): "
                & FORMAT ( DIVIDE ( _mkt, _chg ), "0%" ) & " from markets, "
                & FORMAT ( DIVIDE ( _flow, _chg ), "0%" ) & " from net new money",
        _year & " AUM " & IF ( _chg >= 0, "rose ", "fell " ) & _chgTxt & " (" & _yoy & "): market change "
            & _mktTxt & ", net new money " & _flowTxt
    )
```

Supporting change to the base measure:

```DAX
Market Change =
VAR _ly = [Ending AUM LY]
RETURN IF ( NOT ISBLANK ( _ly ), ( [Ending AUM] - _ly ) - [Net Flows] )
```

### Output of the final measure

| Year | Title |
|---|---|
| 2020 | 2020 is the first year of data: there is no prior year to compare |
| 2021 | 2021 AUM grew $1.88bn (+23.1%): 97% from markets, 3% from net new money |
| 2022 | 2022 AUM fell $702M (-7.0%): market change -$778M, net new money +$76M |
| 2023 | 2023 AUM grew $1.34bn (+14.4%): 94% from markets, 6% from net new money |
| **2024** | **2024 AUM grew $2.08bn (+19.6%): 96% from markets, 4% from net new money** |
| none | Select one year to see where AUM growth came from |

### What changed and why

| Change | Why |
|---|---|
| Scale by dividing (`/ 1e9`, `/ 1e6`) instead of `,,,` in the format pattern | The pattern scaling did not work in DAX `FORMAT`. Dividing is explicit and testable, and the title switches between bn and M by size |
| Shares only when the change and both parts are positive; otherwise state both amounts with signs | "Share of growth" has no meaning when AUM fell (2022) or when one part is negative. The fallback sentence stays true in every case |
| Market share computed from `[Market Change]` and flow share from `[Net Flows]`, instead of `1 − market share` | Each number traces to one measure, which Part D can reconcile. `1 − x` would hide an error in either measure |
| Guards for no year selected and for the first year | Prevents broken or false text when the slicer is cleared or set to 2020 |
| Added `AUM YoY %` to the title | The MD sees size and rate in one line, the same number as the Ending AUM card's reference label |
| `Market Change` returns blank without a prior year | The draft's 2020 row revealed a bug in the base measure: it returned $8.08bn because a blank LY was treated as 0. This now matches `growth_extract.csv`, where 2020 is blank. 2024 is unchanged |

### Change after the Part D filter audit

The filter audit found a silent change. Clicking a tier or region bar filters the cards and the waterfall (an edited interaction), but the title still read like a firm total: clicking UHNW gave "2024 AUM grew $1.58bn…". The measure now names any tier, region or risk profile that is filtering it:

```DAX
VAR _scope =
    IF ( ISFILTERED ( dim_client[client_tier] ),
        CONCATENATEX ( VALUES ( dim_client[client_tier] ), dim_client[client_tier], ", " ) & " " )
    & IF ( ISFILTERED ( dim_advisor[region] ),
        CONCATENATEX ( VALUES ( dim_advisor[region] ), dim_advisor[region], ", " ) & " " )
    & IF ( ISFILTERED ( dim_client[risk_profile] ),
        "(" & CONCATENATEX ( VALUES ( dim_client[risk_profile] ), dim_client[risk_profile], ", " ) & ") " )
-- used as:  _year & " " & _scope & "AUM grew " & ...
```

| Filter | Title |
|---|---|
| none (firm) | 2024 AUM grew $2.08bn (+19.6%): 96% from markets, 4% from net new money |
| UHNW bar clicked | 2024 UHNW AUM grew $1.58bn (+19.6%): 99% from markets, 1% from net new money |
| Northeast bar clicked | 2024 Northeast AUM grew $735M (+19.4%): 96% from markets, 4% from net new money |
| Risk profile = Conservative | 2024 (Conservative) AUM grew $197M (+14.3%): 93% from markets, 7% from net new money |

### How it is used on Page 1

| Where | Setting | Shows for 2024 |
|---|---|---|
| Title card (visual 1) | Card, Data = `Title Growth Drivers`, category label off, 22 pt | 2024 AUM grew $2.08bn (+19.6%): 96% from markets, 4% from net new money |
| Title card alt text | Format → General → Alt text → fx → `Alt Title` (= `[Title Growth Drivers]`) | same sentence, so screen readers get the headline |
| Tier bar chart title | Format → General → Title → Text → fx → `Title Tier Split` | UHNW drove 76% of 2024 growth; Retail got the most from new money (52% of its growth) |
| Region bar chart title | Format → General → Title → Text → fx → `Title Region Split` | Northeast led with 35% of 2024 growth; new money was only 2.7%–4.4% of growth in every region (one decimal since Part E; it read "3%–4%" before) |
| Waterfall title (added in Part E) | Format → General → Title → Text → fx → `Title Bridge` | Markets added $2.01bn; net new money added $78M |
| Bar chart subtitles (added in Part E) | Format → General → Title → Subtitle → fx → `Subtitle Tier Split` / `Subtitle Region Split` | Net new money share of growth: UHNW 1% · HNW 6% · Retail 52% · Right-click a tier to drill through |

The two bar-chart titles reuse the lessons from the title draft, so their DAX had the guards from the start. Each falls back to a plain label ("Net flows vs. market change by client tier") when no single year is selected or when AUM did not grow, because "share of growth" is then undefined. The full DAX is in `dashboard/hw07_measures.dax`.

**Checked on the built page:** with Year = 2024 and Risk profile = All, the three titles read exactly as in the table above. They agree with the cards ($12.73bn, +19.6%, $77.51M, $2.01bn) and with the waterfall labels ($78M net flows, $2,007M market change).

"""Generate HW07 wireframes (design/) and flows-vs-market prototypes (design/prototypes/)."""
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch

HW = Path(sys.argv[1])
DES = HW / "design"; PROTO = DES / "prototypes"
PROTO.mkdir(parents=True, exist_ok=True)

ACCENT = "#1F5FAD"   # market change (the story)
MUTED = "#A7B4C2"    # net flows
INK = "#222222"; GRID = "#E5E5E5"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "axes.edgecolor": "#888888"})

d = pd.read_csv(HW / "data" / "growth_extract.csv")
y = d[d["year"] == 2024]


def bn(v):
    return f"\${v/1e9:,.2f}bn" if abs(v) >= 1e9 else f"\${v/1e6:,.0f}M"


def tidy(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID); ax.set_axisbelow(True)


def note(fig, text):
    fig.text(0.01, 0.01, text, fontsize=8, color="#666666", ha="left", va="bottom")


# ---------------------------------------------------------------- prototypes
ly, flows, mkt, end = y["ending_aum_ly"].sum(), y["net_flows"].sum(), y["market_change"].sum(), y["ending_aum"].sum()

# A: waterfall
fig, ax = plt.subplots(figsize=(8, 4.5))
steps = [("Ending AUM 2023", 0, ly, "#555555"), ("Net Flows", ly, flows, MUTED),
         ("Market Change", ly + flows, mkt, ACCENT), ("Ending AUM 2024", 0, end, "#555555")]
for i, (lab, base, h, c) in enumerate(steps):
    ax.bar(i, h, bottom=base, color=c, width=0.6)
    ax.text(i, base + h + 1.5e8, ("+" if lab in ("Net Flows", "Market Change") else "") + bn(h),
            ha="center", fontsize=10, color=INK)
ax.set_xticks(range(4), [s[0] for s in steps]); ax.set_ylim(0, 1.45e10)
ax.yaxis.set_major_formatter(lambda v, _: f"${v/1e9:.0f}bn"); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.set_title("Option A — Waterfall: markets added $2.01bn of 2024's $2.08bn AUM growth; net new money $78M",
             loc="left", fontsize=11, color=INK)
note(fig, "Prototype from data/growth_extract.csv (2024 rows summed). Power BI: Waterfall chart, Category = bridge step.")
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(PROTO / "option_a_waterfall.png", dpi=150); plt.close(fig)

# B: stacked bar by tier ($)
t = y.groupby("client_tier")[["net_flows", "market_change"]].sum()
t = t.loc[(t.sum(axis=1)).sort_values().index]
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.barh(t.index, t["net_flows"], color=MUTED, label="Net Flows")
ax.barh(t.index, t["market_change"], left=t["net_flows"], color=ACCENT, label="Market Change")
for i, (tier, r) in enumerate(t.iterrows()):
    ax.text(r.sum() + 2e7, i, f"{bn(r.sum())}  (flows {bn(r['net_flows'])})", va="center", fontsize=9)
ax.set_xlim(0, 2.1e9); ax.xaxis.set_major_locator(matplotlib.ticker.MultipleLocator(5e8)); ax.xaxis.set_major_formatter(lambda v, _: f"${v/1e9:.1f}bn"); tidy(ax)
ax.legend(frameon=False, loc="lower right")
ax.set_title("Option B — Stacked bar ($): UHNW growth was almost all market; flows are visible only in Retail",
             loc="left", fontsize=11, color=INK)
note(fig, "Power BI: Stacked bar chart, Y = dim_client[client_tier], X = Net Flows + Market Change.")
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(PROTO / "option_b_stacked_bar_tier.png", dpi=150); plt.close(fig)

# C: 100% stacked by tier
share = t.div(t.sum(axis=1), axis=0)
share = share.loc[share["net_flows"].sort_values().index]
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.barh(share.index, share["net_flows"], color=MUTED, label="Net Flows")
ax.barh(share.index, share["market_change"], left=share["net_flows"], color=ACCENT, label="Market Change")
for i, (tier, r) in enumerate(share.iterrows()):
    ax.text(r["net_flows"] + 0.01, i, f"{r['net_flows']:.0%} flows", va="center", fontsize=9,
            color="white" if r["net_flows"] > 0.2 else INK, ha="left")
ax.set_xlim(0, 1); ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0%}"); tidy(ax)
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
ax.set_title("Option C — 100% stacked bar: Retail growth was 52% new money; UHNW under 1%",
             loc="left", fontsize=11, color=INK)
note(fig, "Power BI: 100% stacked bar chart. Hides the size of each tier's growth.")
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(PROTO / "option_c_100pct_stacked_tier.png", dpi=150); plt.close(fig)

# D: clustered bar by region
r = y.groupby("region")[["net_flows", "market_change"]].sum().sort_values("market_change")
fig, ax = plt.subplots(figsize=(8, 4.2))
idx = range(len(r)); h = 0.38
ax.barh([i + h / 2 for i in idx], r["market_change"], height=h, color=ACCENT, label="Market Change")
ax.barh([i - h / 2 for i in idx], r["net_flows"], height=h, color=MUTED, label="Net Flows")
for i, (_, row) in enumerate(r.iterrows()):
    ax.text(row["market_change"] + 1e7, i + h / 2, bn(row["market_change"]), va="center", fontsize=8)
    ax.text(row["net_flows"] + 1e7, i - h / 2, bn(row["net_flows"]), va="center", fontsize=8)
ax.set_yticks(list(idx), r.index); ax.xaxis.set_major_formatter(lambda v, _: f"${v/1e6:,.0f}M"); tidy(ax)
ax.legend(frameon=False, loc="lower right")
ax.set_title("Option D — Clustered bar by region: every region grew on markets; flows ≤ $32M each",
             loc="left", fontsize=11, color=INK)
note(fig, "Power BI: Clustered bar chart, Y = dim_advisor[region].")
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(PROTO / "option_d_clustered_bar_region.png", dpi=150); plt.close(fig)


# ---------------------------------------------------------------- wireframes
def box(ax, x, y_, w, h, title, body="", fc="#F4F6F9"):
    ax.add_patch(FancyBboxPatch((x, y_), w, h, boxstyle="round,pad=0.002,rounding_size=0.008",
                                fc=fc, ec="#5A6B7D", lw=1))
    ax.text(x + 0.008, y_ + h - 0.012, title, fontsize=8.5, weight="bold", va="top", color=INK)
    if body:
        ax.text(x + 0.008, y_ + h - 0.045, body, fontsize=7, va="top", color="#333333", linespacing=1.35)


def canvas(title):
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes((0, 0, 1, 1)); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.axis("off"); ax.add_patch(plt.Rectangle((0.005, 0.005), 0.99, 0.99, fill=False, ec="#999999"))
    ax.text(0.012, 0.985, title, fontsize=9, color="#888888", va="top")
    return fig, ax


fig, ax = canvas("WIREFRAME — Page 1: Growth Drivers (16:9)")
box(ax, 0.012, 0.86, 0.62, 0.10, "[1] Dynamic insight title (text box / card, formatting measure)",
    "[Title 1 Insight]: \"2024 AUM grew $2.08bn — 96% from markets, 4% from net new money\"\n"
    "Q: What is the one-line answer for the selected year?")
box(ax, 0.645, 0.86, 0.165, 0.10, "[2] Slicer: Year", "dim_date[year], dropdown,\nsingle select, saved = 2024\nQ: Which year?")
box(ax, 0.82, 0.86, 0.168, 0.10, "[3] Slicer: Risk profile", "dim_client[risk_profile],\ndropdown, multi-select\nQ: Does it hold for each risk group?")
kp = [("[4] Card: Ending AUM", "[Ending AUM]\nreference label: [AUM YoY %]\nQ: How big are we now?"),
      ("[5] Card: Net Flows", "[Net Flows]\nQ: How much new money\n(deposits − withdrawals)?"),
      ("[6] Card: Market Change", "[Market Change]\nQ: How much came from\nperformance & other effects?"),
      ("[7] Card: Organic Growth Rate", "[Organic Growth Rate]\n= Net Flows ÷ Ending AUM LY\nQ: Is new money growing the book?")]
for i, (t_, b_) in enumerate(kp):
    box(ax, 0.012 + i * 0.2445, 0.70, 0.2345, 0.145, t_, b_, fc="#FFFFFF")
box(ax, 0.012, 0.145, 0.43, 0.54, "[8] Waterfall: AUM bridge LY → Ending",
    "Category: 'Bridge'[Step] (Ending AUM LY, Net Flows, Market Change)\nY: [Bridge Value] (SWITCH on step)\n"
    "Total bar = Ending AUM; axis starts at $0; colours: flows muted, market accent\n"
    "Q: Did markets or new money grow AUM this year?\nTooltip: Ending AUM LY, Ending AUM")
box(ax, 0.452, 0.42, 0.536, 0.265, "[9] Stacked bar: growth split by client tier",
    "Y: dim_client[client_tier] (sorted by total growth, desc)\nX: [Net Flows], [Market Change]\n"
    "Tooltip: [Organic Growth Rate]\nQ: Which segments drove growth, and how?\n"
    "Drill-through → Page 2 (Segment Detail) on client_tier")
box(ax, 0.452, 0.145, 0.536, 0.265, "[10] Stacked bar: growth split by region",
    "Y: dim_advisor[region] (sorted by total growth, desc)\nX: [Net Flows], [Market Change]\n"
    "Tooltip: [Organic Growth Rate]\nQ: Which regions drove growth?\n"
    "Interaction: cross-filters [9] (highlight)")
box(ax, 0.012, 0.02, 0.976, 0.11, "[11] Caveat text box (always visible)",
    "Market Change = (Ending AUM − Ending AUM LY) − Net Flows. It is not pure investment return: it also contains fees, dividends\n"
    "and other cash effects, and AUM that arrives or leaves without a Deposit/Withdrawal record (new clients 2021–22, departures 2023).",
    fc="#FFF8E6")
fig.savefig(DES / "wireframe_page1.png", dpi=110); plt.close(fig)

fig, ax = canvas("WIREFRAME — Page 2: Segment Detail (drill-through target, hidden from navigation)")
box(ax, 0.012, 0.86, 0.07, 0.10, "[1] Back", "button\n(auto-created)")
box(ax, 0.09, 0.86, 0.60, 0.10, "[2] Dynamic subtitle (card, SELECTEDVALUE)",
    "\"UHNW clients · 2024 · all regions\"\nQ: Which segment and year am I looking at?")
box(ax, 0.70, 0.86, 0.288, 0.10, "Drill-through well", "dim_client[client_tier]\n(optional: dim_advisor[region])\nKeep all filters = On")
cards = [("[3] Ending AUM", "[Ending AUM]"), ("[4] Ending Clients", "[Ending Clients]"),
         ("[5] Avg AUM per Client", "[Avg AUM per Client]"), ("[6] Fee Yield (bps)", "[Fee Yield (bps)]"),
         ("[7] AUM-Weighted Alpha", "[AUM-Weighted Alpha]\nref. label: [Alpha Signal]")]
for i, (t_, b_) in enumerate(cards):
    box(ax, 0.012 + i * 0.1955, 0.70, 0.1855, 0.145, t_, b_ + "\nQ: How big / how profitable /\nhow well run is this segment?", fc="#FFFFFF")
box(ax, 0.012, 0.03, 0.45, 0.655, "[8] Line chart: AUM trend for the segment",
    "X: dim_date[year], dim_date[month] (hierarchy, monthly)\nY: [Ending AUM]  (solid, accent)\n"
    "   [Ending AUM LY] (dashed, grey)\nQ: How did the segment's AUM move through the year vs last year?")
box(ax, 0.472, 0.03, 0.516, 0.655, "[9] Table: Top 10 clients by Ending AUM",
    "Rows: dim_client[client_id], first_name, last_name, dim_advisor[region]\n"
    "Values: [Ending AUM] (data bars), [AUM YoY %], [Net Flows],\n        [AUM-Weighted Alpha] (icons / colour rule)\n"
    "Visual-level filter: client_id Top N = 10 by [Ending AUM]\nQ: Who are the clients that matter most in this segment?")
fig.savefig(DES / "wireframe_page2.png", dpi=110); plt.close(fig)
print("done")

"""Growth Overview: the Assignment 7 Growth Drivers page, rebuilt in Streamlit.

Question: where did this year's AUM growth come from (markets or new money),
and which client tiers and regions drove it?
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat import ui

st.title("Growth Overview")
ui.filter_caption()

year, _, _ = ui.filters()
selected = ui.apply_shared_filters(st.session_state["monthly"])   # all years: LY and trend need them
ui.stop_if_empty(selected)
this_year = selected[selected["year"] == year]
ui.stop_if_empty(this_year, f"No data for {year} in this selection.")

scope = ui.scope_label()
g = m.growth_split(selected, year)
first_year = m.is_missing(g["ending_aum_ly"])


def headline(g, year, scope):
    """Insight title, with the guards from the Assignment 7 DAX title measure."""
    who = "" if scope == "Firm" else f"{scope} "
    change, market, flows = g["aum_change"], g["market_change"], g["net_flows"]
    if m.is_missing(change):
        return f"{year} is the first year of data: there is no prior year to compare"
    size = f"{m.money(abs(change))} ({m.pct(g['aum_yoy'], signed=True)})"
    if change > 0 and market >= 0 and flows >= 0:
        return (f"{year} {who}AUM grew {size}: {market / change:.0%} from markets, "
                f"{flows / change:.0%} from net new money")
    verb = "rose" if change >= 0 else "fell"
    return (f"{year} {who}AUM {verb} {size}: market change {ui.signed_money(market)}, "
            f"net new money {ui.signed_money(flows)}")


st.subheader(headline(g, year, scope))

# --- KPI cards ---------------------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", m.money(g["ending_aum"]),
          None if first_year else f"{m.pct(g['aum_yoy'], signed=True)} vs {year - 1}",
          border=True, help="AUM on the last snapshot of the year (a balance, never summed across months).")
c2.metric("Net Flows", m.money(g["net_flows"]), border=True,
          help="Deposits − withdrawals during the year.")
c3.metric("Market Change", m.money(g["market_change"]), border=True,
          help="(Ending AUM − Ending AUM last year) − Net Flows. n/a for the first year.")
c4.metric("Organic Growth Rate", m.pct(g["organic_growth"], digits=2), border=True,
          help="Net Flows ÷ Ending AUM last year. n/a for the first year.")

# --- Flows vs. market: waterfall + split by tier and region ------------------


def split(df, by):
    """growth_split() for each value of `by`, sorted by AUM change (largest first)."""
    rows = [{by: key, **m.growth_split(group, year)} for key, group in df.groupby(by)]
    out = pd.DataFrame(rows).dropna(subset=["ending_aum"])
    return out.sort_values("aum_change", ascending=False).reset_index(drop=True)


def split_title(table, by, total_change):
    """Insight title for a split chart; a plain label when shares of growth are undefined."""
    label = "client tier" if by == "client_tier" else "region"
    plain = f"Net flows vs. market change by {label}, {year}"
    ok = (len(table) > 0 and total_change > 0 and (table["aum_change"] > 0).all()
          and (table["net_flows"] >= 0).all() and (table["market_change"] >= 0).all())
    if not ok:
        return plain
    flow_share = table["net_flows"] / table["aum_change"]
    lead = table.iloc[0]
    if len(table) == 1:
        return f"{lead[by]}: {flow_share.iloc[0]:.0%} of {year} growth came from new money"
    lead_txt = f"{lead[by]} drove {lead['aum_change'] / total_change:.0%} of {year} growth"
    if by == "client_tier":
        top = table.loc[flow_share.idxmax(), by]
        return f"{lead_txt}; {top} got the most from new money ({flow_share.max():.0%} of its growth)"
    return (f"{lead_txt}; new money was only {flow_share.min():.1%}–{flow_share.max():.1%} "
            f"of growth in every region")


def split_chart(table, by, title):
    """Stacked horizontal bars: Net Flows (grey) + Market Change (accent), total at the end, from $0."""
    fig = go.Figure()
    for col, name, colour in [("net_flows", "Net Flows", ui.MUTED),
                              ("market_change", "Market Change", ui.ACCENT)]:
        fig.add_trace(go.Bar(
            y=table[by], x=table[col] / 1e6, name=name, orientation="h",
            marker_color=colour,
            hovertemplate=f"%{{y}} · {name}: $%{{x:,.1f}}M<extra></extra>",
        ))
    fig.add_trace(go.Scatter(   # total AUM change at the end of each bar
        y=table[by], x=table["aum_change"].clip(lower=0) / 1e6,
        text=[m.money(v) for v in table["aum_change"]], mode="text",
        textposition="middle right", showlegend=False, hoverinfo="skip",
    ))
    fig.update_layout(barmode="relative")
    fig.update_yaxes(categoryorder="array", categoryarray=list(table[by])[::-1])  # largest on top
    low = min(0.0, (table[["net_flows", "market_change"]].clip(upper=0).sum(axis=1) / 1e6).min())
    high = max(0.0, table["aum_change"].max() / 1e6)
    fig.update_xaxes(range=[low * 1.15, high * 1.18],   # room for the total labels at the bar ends
                     tickprefix="$", ticksuffix="M", tickformat=",.0f")
    return ui.base_layout(fig, title, height=150 + 45 * len(table), wrap=55)


left, right = st.columns([5, 6])

with left:
    if first_year:
        st.info(f"{year} is the first year in the data, so there is no prior-year AUM to "
                "bridge from. Pick 2021 or later to see the flows-vs-market split.")
    else:
        steps = [f"Ending AUM {year - 1}", "Net Flows", "Market Change", f"Ending AUM {year}"]
        values = [g["ending_aum_ly"], g["net_flows"], g["market_change"], g["ending_aum"]]
        fig = go.Figure(go.Waterfall(
            x=steps, y=[v / 1e6 for v in values[:3]] + [0],
            measure=["absolute", "relative", "relative", "total"],
            text=[m.money(v) for v in values], textposition="outside",
            increasing={"marker": {"color": ui.ACCENT}},
            decreasing={"marker": {"color": ui.LAGGING}},
            totals={"marker": {"color": ui.DARK}},
            connector={"line": {"color": ui.MUTED, "width": 1}},
            hovertemplate="%{x}: $%{y:,.1f}M<extra></extra>",
        ))
        fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="M", tickformat=",.0f")
        title = (f"Markets added {m.money(g['market_change'])}; net new money added "
                 f"{m.money(g['net_flows'])}"
                 if g["market_change"] >= 0 and g["net_flows"] >= 0 else
                 f"Market change {ui.signed_money(g['market_change'])}; net new money "
                 f"{ui.signed_money(g['net_flows'])}")
        ui.base_layout(fig, title, height=470)
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, width="stretch",
                        alt=f"Waterfall from {year - 1} AUM {m.money(values[0])} plus net flows "
                            f"{m.money(values[1])} plus market change {m.money(values[2])} "
                            f"to {year} AUM {m.money(values[3])}.")
        st.caption(f"$ millions. Axis starts at $0, so the small net-flows step is drawn to scale. "
                   f"Ending AUM {year - 1} + Net Flows + Market Change = Ending AUM {year}.")

with right:
    if not first_year:
        for by in ["client_tier", "region"]:
            table = split(selected, by)
            st.plotly_chart(split_chart(table, by, split_title(table, by, g["aum_change"])),
                            width="stretch",
                            alt=f"Net flows and market change by {by.replace('_', ' ')}: " +
                                "; ".join(f"{r[by]} {m.money(r['aum_change'])}"
                                          for _, r in table.iterrows()))

st.caption("**About Market Change.** Market Change = (Ending AUM − Ending AUM LY) − Net Flows: the "
           "part of the year's AUM change not explained by net new money. It includes investment "
           "performance and fees, dividends and other cash effects, so it is not pure market return. "
           "In 2021–2023 it also absorbs AUM from clients who joined or left without a matching deposit "
           "or withdrawal record; 2024 had no joiners or leavers. See the About page.")

# --- Segment detail (Assignment 7 Page 2) -------------------------------------
st.divider()
st.subheader(f"{scope} segment detail, {year}")

alpha = m.weighted_alpha(this_year)
s1, s2, s3, s4 = st.columns(4)
s1.metric("Ending Clients", f"{m.ending_clients(this_year):,}", border=True)
s2.metric("Avg AUM per Client", m.money(m.avg_aum_per_client(this_year)), border=True)
s3.metric("Fee Yield", ui.bps(m.fee_yield_bps(this_year)), border=True,
          help="Fees × 12 × 10,000 ÷ the sum of monthly AUM: annual revenue per dollar managed.")
s4.metric("AUM-Weighted Alpha (YTD)", m.pct(alpha, digits=2, signed=True),
          m.alpha_signal(alpha), delta_color="off", delta_arrow="off", border=True,
          help="Σ(AUM × active alpha) ÷ Σ AUM on the last snapshot, suspect returns excluded. "
               "Outperforming ≥ +2%, Lagging ≤ −2%, otherwise In line.")

trend_title = (f"{scope} AUM by month: {year} vs {year - 1}" if not first_year
               else f"{scope} AUM by month, {year}")
st.plotly_chart(ui.aum_trend(selected[selected["year"].isin([year - 1, year])], year, trend_title),
                width="stretch",
                alt=f"Line chart of ending AUM by month for {year} and {year - 1}.")
st.caption("Ending AUM at each month's snapshot (1st of the month). Solid = selected year, "
           "dashed = prior year. Axis starts at $0.")

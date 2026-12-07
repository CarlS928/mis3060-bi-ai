"""Advisor Explorer: a scorecard of every advisor, then a drill into one advisor.

Question: which advisors are growing faster or slower than the firm, and what
does one advisor's book look like?
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import data
from wildcat import metrics as m
from wildcat import ui

st.title("Advisor Explorer")
ui.filter_caption()

year, tiers, _ = ui.filters()
monthly = st.session_state["monthly"]
selected = ui.apply_shared_filters(monthly)
ui.stop_if_empty(selected)

# The firm benchmark: same year and client tiers, ALL regions, so the Region
# filter narrows the list of advisors without moving the yardstick.
firm = monthly[monthly["client_tier"].isin(tiers)]
firm_g = m.growth_split(firm, year)
firm_rate = m.effective_fee_rate_bps(firm[firm["year"] == year])

# --- Scorecard ---------------------------------------------------------------
rows = []
for (advisor_id, advisor, region), book in selected.groupby(["advisor_id", "advisor", "region"]):
    this_year = book[book["year"] == year]
    if m.ending_clients(this_year) == 0:
        continue
    g = m.growth_split(book, year)
    gap = g["aum_yoy"] - firm_g["aum_yoy"]
    rate = m.effective_fee_rate_bps(this_year)
    alpha = m.weighted_alpha(this_year)
    rows.append({
        "advisor_id": advisor_id,
        "Advisor": advisor,
        "Region": region,
        "Ending AUM ($M)": g["ending_aum"] / 1e6,
        "Clients": m.ending_clients(this_year),
        "AUM YoY %": g["aum_yoy"] * 100,
        "Gap vs firm (pts)": gap * 100,
        "Flag": m.growth_gap_flag(gap),
        "Fee rate (bps)": rate,
        "Fee rate gap (bps)": rate - firm_rate,
        "Alpha YTD %": alpha * 100,
        "Alpha signal": m.alpha_signal(alpha),
    })
score = pd.DataFrame(rows)
ui.stop_if_empty(score, f"No advisor has clients in {year} for this selection.")
score = score.sort_values("Ending AUM ($M)", ascending=False).reset_index(drop=True)

first_year = m.is_missing(firm_g["aum_yoy"])
if first_year:
    st.subheader(f"{len(score)} advisors in {year}; growth gaps start in {year + 1} "
                 "(no prior year to compare)")
else:
    ahead = (score["Flag"] == "Ahead of firm").sum()
    behind = (score["Flag"] == "Behind firm").sum()
    verb = "grew" if firm_g["aum_yoy"] >= 0 else "fell"
    noun = "advisor" if len(score) == 1 else "advisors"
    st.subheader(f"Firm AUM {verb} {m.pct(abs(firm_g['aum_yoy']))} in {year}: {ahead} of {len(score)} "
                 f"{noun} were ≥ 1.5 pts ahead, {behind} were ≥ 1.5 pts behind")

    # Gap chart: sorted, from zero; colour only for the flagged advisors.
    gaps = score.sort_values("Gap vs firm (pts)")
    colours = gaps["Flag"].map({"Ahead of firm": ui.ACCENT, "Behind firm": ui.LAGGING}).fillna(ui.MUTED)
    fig = go.Figure(go.Bar(
        x=gaps["Gap vs firm (pts)"], y=gaps["Advisor"], orientation="h", marker_color=colours,
        customdata=gaps[["AUM YoY %", "Region"]],
        hovertemplate="%{y} (%{customdata[1]}): %{customdata[0]:.1f}% growth, "
                      "%{x:+.1f} pts vs firm<extra></extra>",
    ))
    fig.update_xaxes(ticksuffix=" pts", zeroline=True, zerolinecolor=ui.DARK)
    for x in (-m.GROWTH_GAP_FLAG * 100, m.GROWTH_GAP_FLAG * 100):
        fig.add_vline(x=x, line_dash="dot", line_color=ui.MUTED)
    ui.base_layout(fig, f"AUM growth vs. the firm ({m.pct(firm_g['aum_yoy'])}), {year}: "
                        "blue = 1.5 pts or more ahead, orange = 1.5 pts or more behind",
                   height=140 + 22 * len(gaps))
    st.plotly_chart(fig, width="stretch",
                    alt="Bar chart of each advisor's AUM growth minus the firm's, sorted. " +
                        "; ".join(f"{a} {x:+.1f} pts"
                                  for a, x in zip(gaps["Advisor"], gaps["Gap vs firm (pts)"])))

st.dataframe(
    score.drop(columns="advisor_id"),
    hide_index=True,
    width="stretch",
    column_config={
        "Ending AUM ($M)": st.column_config.ProgressColumn(
            "Ending AUM", format="$%.0fM", min_value=0,
            max_value=float(score["Ending AUM ($M)"].max())),
        "Clients": st.column_config.NumberColumn(format="%d"),
        "AUM YoY %": st.column_config.NumberColumn(format="%.1f%%"),
        "Gap vs firm (pts)": st.column_config.NumberColumn(
            format="%+.1f", help="Advisor AUM YoY % − firm AUM YoY % (same tiers, all regions)."),
        "Flag": st.column_config.TextColumn(help="Ahead / Behind when the gap is 1.5 pts or more."),
        "Fee rate (bps)": st.column_config.NumberColumn(
            format="%.1f", help="Effective fee rate: fees × 12 × 10,000 ÷ fee basis."),
        "Fee rate gap (bps)": st.column_config.NumberColumn(
            format="%+.1f", help="Advisor fee rate − firm fee rate. Mostly reflects the client-tier mix."),
        "Alpha YTD %": st.column_config.NumberColumn(format="%+.2f%%"),
    },
)
st.caption(f"Firm benchmark: {m.pct(firm_g['aum_yoy'])} AUM growth and {ui.bps(firm_rate)} fee rate "
           f"for the selected tiers across all regions. Fee-rate gaps mostly reflect each advisor's "
           f"tier mix (Retail pays more per dollar than UHNW), so they are not flagged.")

# --- Drill into one advisor -------------------------------------------------
st.divider()
names = list(score["Advisor"])
if st.session_state.get("advisor") not in names:   # filters changed: pick the largest book
    st.session_state["advisor"] = names[0]
name = st.selectbox("Drill into one advisor", names, key="advisor")
pick = score[score["Advisor"] == name].iloc[0]
book = selected[selected["advisor_id"] == pick["advisor_id"]]
this_year = book[book["year"] == year]
g = m.growth_split(book, year)
alpha = m.weighted_alpha(this_year)

st.subheader(f"{name} · {pick['Region']} · {year}")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Ending AUM", m.money(g["ending_aum"]),
          None if m.is_missing(g["aum_yoy"]) else
          f"{m.pct(g['aum_yoy'], signed=True)} ({pick['Gap vs firm (pts)']:+.1f} pts vs firm)",
          border=True)
k2.metric("Clients", f"{m.ending_clients(this_year):,}", border=True)
k3.metric("Fee rate", ui.bps(pick["Fee rate (bps)"]),
          f"{pick['Fee rate gap (bps)']:+.1f} bps vs firm", delta_color="off", delta_arrow="off",
          border=True)
k4.metric("AUM-Weighted Alpha (YTD)", m.pct(alpha, digits=2, signed=True), m.alpha_signal(alpha),
          delta_color="off", delta_arrow="off", border=True)

left, right = st.columns([5, 6])
with left:
    st.plotly_chart(ui.aum_trend(book[book["year"].isin([year - 1, year])], year,
                                 f"{name}'s AUM by month: {year} vs {year - 1}"),
                    width="stretch", alt=f"Line chart of {name}'s ending AUM by month.")

with right:
    snaps = ui.apply_shared_filters(st.session_state["clients"])
    snaps = snaps[(snaps["advisor_id"] == pick["advisor_id"]) & snaps["year"].isin([year - 1, year])]
    # Only clients still on the book at year end: a departed client's last
    # balance is not part of Ending AUM, so it cannot be a share of it.
    summary = data.client_year_summary(snaps, year)
    top10 = summary[summary["active_at_year_end"]].head(10)
    share = top10["ending_aum"].sum() / g["ending_aum"]
    st.markdown(f"**{name}'s top 10 clients hold {share:.0%} of the book**")
    st.dataframe(
        top10[["client_id", "client", "client_tier", "ending_aum", "aum_yoy", "alpha", "alpha_signal"]]
        .assign(aum_yoy=lambda d: d["aum_yoy"] * 100, alpha=lambda d: d["alpha"] * 100),
        hide_index=True,
        width="stretch",
        column_config={
            "client_id": st.column_config.NumberColumn("Client ID", format="%d"),
            "client": "Client",
            "client_tier": "Tier",
            "ending_aum": st.column_config.ProgressColumn(
                "Ending AUM", format="dollar", min_value=0,
                max_value=float(top10["ending_aum"].max())),
            "aum_yoy": st.column_config.NumberColumn("AUM YoY %", format="%.1f%%"),
            "alpha": st.column_config.NumberColumn("Alpha YTD %", format="%+.2f%%"),
            "alpha_signal": "Alpha signal",
        },
    )
    st.caption("Clients on the book at year end. Alpha is blank when the client's last return of "
               "the year is flagged as suspect.")

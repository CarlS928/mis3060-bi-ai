import pandas as pd
import plotly.express as px
import streamlit as st

import wildcat_data as wd

st.set_page_config(page_title="Wildcat Capital KPIs", layout="wide")
st.title("Wildcat Capital — KPI Overview")


@st.cache_data
def load_monthly():
    """Read the CSVs once and keep the monthly table in memory."""
    return wd.build_monthly(wd.load_tables())


def pct_change(current, previous):
    """Change vs the previous year, as text like '+19.6%'."""
    if previous is None or previous == 0:
        return None
    return f"{(current - previous) / abs(previous):+.1%}"


monthly = load_monthly()

# --- Sidebar filters -------------------------------------------------------
years = sorted(monthly["year"].unique())
tiers = ["Retail", "HNW", "UHNW"]
regions = sorted(monthly["region"].unique())

st.sidebar.header("Filters")
year = st.sidebar.selectbox("Year", years, index=len(years) - 1)
chosen_tiers = st.sidebar.multiselect("Client tier", tiers, default=tiers)
chosen_regions = st.sidebar.multiselect("Region", regions, default=regions)

# One line under the title that states the active filters.
def describe(chosen, everything):
    if len(chosen) == len(everything):
        return "all"
    return ", ".join(chosen) if chosen else "none"

st.caption(f"Year: {year} · Client tier: {describe(chosen_tiers, tiers)} · "
           f"Region: {describe(chosen_regions, regions)}")

# --- Apply the filters in ONE place ----------------------------------------
# Every card and chart below uses `filtered` (or a year slice of it).
filtered = monthly[monthly["client_tier"].isin(chosen_tiers)
                   & monthly["region"].isin(chosen_regions)]

if filtered.empty:
    st.warning("No data for this selection. Pick at least one client tier "
               "and one region in the sidebar.")
    st.stop()

this_year = filtered[filtered["year"] == year]
last_year = filtered[filtered["year"] == year - 1]
has_last_year = not last_year.empty  # False for the first year (2020)

# --- KPI cards -------------------------------------------------------------
aum_now = wd.ending_aum(this_year)
fees_now = wd.total_fees(this_year)
flows_now = wd.net_flows(this_year)
fee_rate = wd.effective_fee_rate_bps(this_year)

aum_before = wd.ending_aum(last_year) if has_last_year else None
fees_before = wd.total_fees(last_year) if has_last_year else None
flows_before = wd.net_flows(last_year) if has_last_year else None

card1, card2, card3, card4 = st.columns(4)
card1.metric("Ending AUM", wd.money(aum_now),
             pct_change(aum_now, aum_before), border=True)
card2.metric("Total Fees", wd.money(fees_now),
             pct_change(fees_now, fees_before), border=True)
card3.metric("Net Flows", wd.money(flows_now),
             pct_change(flows_now, flows_before), border=True)
card4.metric("Effective Fee Rate", f"{fee_rate:.1f} bps", border=True)

if has_last_year:
    st.caption(f"Changes are {year} vs {year - 1}.")
else:
    st.caption(f"{year} is the first year in the data, so there is no % change.")

ACCENT = "#118DFF"  # one accent color for the thing that matters
GREY = "#C8C8C8"    # everything else

tab_trend, tab_tiers, tab_advisors = st.tabs(["Trend", "Fees by tier", "Top advisors"])

# --- Tab 1: AUM trend (all years, selected tiers and regions) --------------
with tab_trend:
    # Add up AUM across tiers and advisors WITHIN each month (one total per month).
    aum_by_month = filtered.groupby("month", as_index=False)["ending_aum"].sum()
    aum_by_month["aum_billions"] = aum_by_month["ending_aum"] / 1e9  # for the axis

    fig = px.line(
        aum_by_month,
        x="month",
        y="aum_billions",
        markers=True,
        title="Ending AUM by month, 2020–2024",
        labels={"month": "Month", "aum_billions": "Ending AUM"},
    )
    fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="B")
    fig.update_traces(hovertemplate="%{x|%b %Y}<br>$%{y:.2f}B<extra></extra>")
    st.plotly_chart(fig, width="stretch")

# --- Tab 2: Fees by client tier (selected year) ----------------------------
with tab_tiers:
    fees_by_tier = (this_year.groupby("client_tier", as_index=False)["fees"].sum()
                    .sort_values("fees", ascending=False))
    top_tier = fees_by_tier["client_tier"].iloc[0]
    fees_by_tier["color"] = [ACCENT if t == top_tier else GREY
                             for t in fees_by_tier["client_tier"]]
    fees_by_tier["fees_millions"] = fees_by_tier["fees"] / 1e6

    fig = px.bar(
        fees_by_tier,
        x="fees_millions",
        y="client_tier",
        orientation="h",
        title=f"{top_tier} clients generate the most fees in {year}",
        labels={"fees_millions": "Total fees", "client_tier": ""},
    )
    fig.update_traces(marker_color=fees_by_tier["color"],
                      hovertemplate="%{y}: $%{x:.1f}M<extra></extra>")
    fig.update_yaxes(categoryorder="array",
                     categoryarray=fees_by_tier["client_tier"][::-1])  # largest on top
    fig.update_xaxes(rangemode="tozero", tickprefix="$", ticksuffix="M")
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")

# --- Tab 3: Top 10 advisors by fees (selected year) ------------------------
with tab_advisors:
    rows = []
    for (advisor, region), group in this_year.groupby(["advisor", "region"]):
        rows.append({
            "Advisor": advisor,
            "Region": region,
            "Fees": wd.total_fees(group),
            "Fee rate (bps)": wd.effective_fee_rate_bps(group),  # from sums
        })
    top10 = (pd.DataFrame(rows).sort_values("Fees", ascending=False)
             .head(10).reset_index(drop=True))

    leader = top10.iloc[0]
    fig = px.bar(
        top10.iloc[::-1],  # reversed so the largest is drawn on top
        x="Fees",
        y="Advisor",
        orientation="h",
        title=f"{leader['Advisor']} leads all advisors with "
              f"${leader['Fees'] / 1e6:.2f}M in fees in {year}",
        labels={"Advisor": ""},
    )
    # Grey for everyone, blue for the leader (drawn last, i.e. on top).
    fig.update_traces(marker_color=[GREY] * (len(top10) - 1) + [ACCENT],
                      hovertemplate="%{y}: $%{x:,.0f}<extra></extra>")
    fig.update_xaxes(rangemode="tozero", tickprefix="$", tickformat=",.0f")
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        top10,
        hide_index=True,
        width="stretch",
        column_config={
            "Fees": st.column_config.NumberColumn("Fees", format="dollar"),
            "Fee rate (bps)": st.column_config.NumberColumn(
                "Fee rate (bps)", format="%.1f"),
        },
    )

    st.download_button(
        "Download this table (CSV)",
        data=top10.to_csv(index=False).encode("utf-8"),
        file_name=f"wildcat_top_advisors_{year}.csv",
        mime="text/csv",
    )

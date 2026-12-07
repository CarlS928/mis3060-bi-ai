"""Client Explorer: find clients by profile and size, download the list, look at one client.

Question: which clients match a profile, and is one client beating their benchmark?
"""

import plotly.graph_objects as go
import streamlit as st

from wildcat import data
from wildcat import metrics as m
from wildcat import ui

st.title("Client Explorer")
ui.filter_caption()

year, _, _ = ui.filters()
snaps = ui.apply_shared_filters(st.session_state["clients"])
ui.stop_if_empty(snaps)
snaps = snaps[snaps["year"].isin([year - 1, year])]
summary = data.client_year_summary(snaps, year)
ui.stop_if_empty(summary, f"No clients in {year} for this selection.")

# --- Page filters (this page only) ---------------------------------------------
NO_LIMIT = float("inf")   # top step: never drops a client, however large
AUM_STEPS = [0, 250e3, 500e3, 1e6, 5e6, 10e6, 25e6, 50e6, 100e6, NO_LIMIT]


def step_label(value):
    return "No limit" if value == NO_LIMIT else m.money(value)


profiles = sorted(summary["risk_profile"].dropna().unique())

# The risk-profile options depend on the sidebar filters, so its default goes
# into session state (a saved choice that is no longer an option is dropped).
state = st.session_state
state["risk_profiles"] = [p for p in state.get("risk_profiles", profiles) if p in profiles]

f1, f2, f3 = st.columns([3, 3, 2])
chosen_profiles = f1.multiselect("Risk profile", profiles, key="risk_profiles")
low, high = f2.select_slider("Ending AUM range", options=AUM_STEPS, key="aum_range",
                             value=(AUM_STEPS[0], AUM_STEPS[-1]), format_func=step_label)
exclude_suspect = f3.checkbox("Exclude suspect returns", value=True, key="exclude_suspect",
                              help="Leave out clients with any month in the year whose return is "
                                   "flagged as suspect (is_return_suspect = 1).")

keep = (summary["risk_profile"].isin(chosen_profiles)
        & summary["ending_aum"].between(low, high))
suspect_left_out = int((keep & (summary["suspect_months"] > 0)).sum()) if exclude_suspect else 0
if exclude_suspect:
    keep &= summary["suspect_months"] == 0
listed = summary[keep]
ui.stop_if_empty(listed, "No clients match these filters. Add risk profiles, widen the AUM range "
                         "or include suspect returns.")

# KPIs of the listed clients, from the metric functions on their snapshot rows.
rows = snaps[(snaps["year"] == year) & snaps["client_id"].isin(listed["client_id"])]
alpha = m.weighted_alpha(rows)
outperforming = (listed["alpha_signal"] == "Outperforming").sum()
lagging = (listed["alpha_signal"] == "Lagging").sum()

st.subheader(f"{outperforming:,} of {len(listed):,} clients beat their benchmark by 2 pts or more "
             f"in {year}; {lagging:,} trailed by 2 pts or more")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Clients listed", f"{len(listed):,}", border=True,
          help=f"{len(summary):,} clients in the sidebar selection before the page filters.")
k2.metric("Ending AUM", m.money(m.ending_aum(rows)), border=True)
k3.metric("AUM-Weighted Alpha (YTD)", m.pct(alpha, digits=2, signed=True), m.alpha_signal(alpha),
          delta_color="off", delta_arrow="off", border=True)
k4.metric("Left out: suspect returns", f"{suspect_left_out:,} clients" if exclude_suspect else "none",
          border=True, help="Clients that match the other filters but have a suspect return in the year.")

departed = listed[~listed["active_at_year_end"]]
if not departed.empty:
    st.caption(f"{len(departed):,} listed clients left during {year}. The list shows their last balance "
               f"({m.money(departed['ending_aum'].sum())} in total), but Ending AUM counts only clients "
               f"on the year's last snapshot, so the list adds up to more than the card.")

# --- Client list + download ------------------------------------------------------
columns = {
    "client_id": "Client ID", "client": "Client", "client_tier": "Tier",
    "risk_profile": "Risk profile", "advisor": "Advisor", "region": "Region",
    "benchmark": "Benchmark", "ending_aum": "Ending AUM", "aum_yoy": "AUM YoY %",
    "return_ytd": "Return YTD %", "benchmark_return_ytd": "Benchmark YTD %",
    "alpha": "Alpha YTD %", "alpha_signal": "Alpha signal", "suspect_months": "Suspect months",
    "status": "Status",
}
percent_cols = ["aum_yoy", "return_ytd", "benchmark_return_ytd", "alpha"]
view = listed[list(columns)].copy()
view[percent_cols] = view[percent_cols] * 100

st.dataframe(
    view.rename(columns=columns),
    hide_index=True,
    width="stretch",
    height=400,
    column_config={
        "Client ID": st.column_config.NumberColumn(format="%d"),
        "Ending AUM": st.column_config.NumberColumn(format="dollar"),
        "AUM YoY %": st.column_config.NumberColumn(format="%.1f%%"),
        "Return YTD %": st.column_config.NumberColumn(format="%+.2f%%"),
        "Benchmark YTD %": st.column_config.NumberColumn(format="%+.2f%%"),
        "Alpha YTD %": st.column_config.NumberColumn(
            format="%+.2f%%", help="Return − benchmark, year to date, at the client's last snapshot. "
                                   "Blank when that return is flagged as suspect."),
        "Suspect months": st.column_config.NumberColumn(format="%d"),
    },
)
download = listed[list(columns)].rename(columns=columns)   # raw values: ratios as decimals
st.download_button(
    f"Download these {len(listed):,} clients (CSV)",
    data=download.to_csv(index=False).encode("utf-8"),
    file_name=f"wildcat_clients_{year}.csv",
    mime="text/csv",
    icon=":material/download:",
)
st.caption(f"Each client's values are taken at their last snapshot in {year}. "
           "In the CSV, percentages are decimals (0.0145 = 1.45%).")

# --- One client: return vs. benchmark -------------------------------------------
st.divider()
ids = list(listed["client_id"])
labels = dict(zip(listed["client_id"],
                  listed["client"] + " (#" + listed["client_id"].astype(str) + ")"))
if st.session_state.get("client") not in ids:     # filters changed: pick the largest client
    st.session_state["client"] = ids[0]
client_id = st.selectbox("Look at one client", ids, key="client", format_func=labels.get)

one = listed[listed["client_id"] == client_id].iloc[0]
history = snaps[(snaps["client_id"] == client_id) & (snaps["year"] == year)].sort_values("month")
client_alpha = m.weighted_alpha(history)

st.subheader(f"{one['client']} · {one['client_tier']} · {one['risk_profile']} · "
             f"advisor {one['advisor']} ({one['region']})")
d1, d2, d3, d4 = st.columns(4)
d1.metric("Ending AUM", m.money(one["ending_aum"]),
          None if m.is_missing(one["aum_yoy"]) else f"{m.pct(one['aum_yoy'], signed=True)} vs {year - 1}",
          border=True)
d2.metric("Return YTD", m.pct(one["return_ytd"], digits=2, signed=True), border=True)
d3.metric(f"Benchmark YTD ({one['benchmark']})", m.pct(one["benchmark_return_ytd"], digits=2, signed=True),
          border=True)
d4.metric("Alpha YTD", m.pct(client_alpha, digits=2, signed=True), m.alpha_signal(client_alpha),
          delta_color="off", delta_arrow="off", border=True)

if m.is_missing(client_alpha):
    title = (f"{one['client']}'s last {year} return is flagged as suspect, so no alpha is reported")
else:
    verb = "beat" if client_alpha >= 0 else "trailed"
    title = (f"{one['client']} {verb} the {one['benchmark']} by {abs(client_alpha) * 100:.2f} pts "
             f"in {year} (year to date)")

x = [ui.MONTHS[d.month - 1] for d in history["month"]]
fig = go.Figure()
fig.add_trace(go.Scatter(x=x, y=history["benchmark_return_ytd"] * 100, name=one["benchmark"],
                         mode="lines", line={"color": ui.MUTED, "dash": "dash", "width": 2},
                         hovertemplate="%{x}: %{y:+.2f}%<extra>benchmark</extra>"))
fig.add_trace(go.Scatter(x=x, y=history["return_ytd"] * 100, name="Client return",
                         mode="lines+markers", line={"color": ui.ACCENT, "width": 3},
                         hovertemplate="%{x}: %{y:+.2f}%<extra>client</extra>"))
flagged = history[history["is_return_suspect"] == 1]
if not flagged.empty:
    fig.add_trace(go.Scatter(x=[ui.MONTHS[d.month - 1] for d in flagged["month"]],
                             y=flagged["return_ytd"] * 100, name="Suspect return",
                             mode="markers", marker={"color": ui.LAGGING, "size": 12, "symbol": "x"},
                             hovertemplate="%{x}: %{y:+.2f}% (flagged)<extra></extra>"))
fig.update_xaxes(categoryorder="array", categoryarray=ui.MONTHS)
fig.update_yaxes(ticksuffix="%", zeroline=True, zerolinecolor=ui.DARK)
st.plotly_chart(ui.base_layout(fig, title), width="stretch",
                alt=f"Line chart of {one['client']}'s year-to-date return vs the {one['benchmark']} "
                    f"by month in {year}.")
st.caption("Year-to-date returns restart every January. Alpha = client return − benchmark return. "
           "Suspect returns (orange ×) are excluded from every alpha in the app.")

"""Streamlit helpers shared by the pages: shared filters, captions, empty states, colours, charts.

The KPI logic stays in metrics.py (no Streamlit there); this file only reads the
sidebar state, formats and draws.
"""

import textwrap

import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m

# Week 11: one accent colour for what matters, grey for everything else.
ACCENT = "#1F63B5"      # Market Change, the selected year, flagged rows
MUTED = "#A9B4C2"       # Net Flows, comparison lines, unflagged rows
DARK = "#555555"        # waterfall total
LAGGING = "#D9730D"     # only for "behind / lagging" (orange: colour-blind safe against blue)

TIERS = ["Retail", "HNW", "UHNW"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# --- Shared filters (drawn by streamlit_app.py, read here) -----------------------

def filters():
    """The shared sidebar filters: (year, tiers, regions)."""
    s = st.session_state
    return s["year"], s["tiers"], s["regions"]


def _describe(chosen, everything):
    if len(chosen) == len(everything):
        return "all"
    return ", ".join(chosen) if chosen else "none"


def filter_caption():
    """One line under the page title that states the shared filters."""
    year, tiers, regions = filters()
    all_regions = st.session_state["all_regions"]
    st.caption(f"Year: {year} · Client tier: {_describe(tiers, TIERS)} · "
               f"Region: {_describe(regions, all_regions)}")


def scope_label():
    """Short name of the selection for titles, e.g. 'UHNW · Northeast' or 'Firm'."""
    _, tiers, regions = filters()
    parts = []
    if len(tiers) < len(TIERS):
        parts.append(", ".join(tiers))
    if len(regions) < len(st.session_state["all_regions"]):
        parts.append(", ".join(regions))
    return " · ".join(parts) if parts else "Firm"


def apply_shared_filters(df):
    """Rows of df in the selected client tiers and regions (all years, so LY and trends still work)."""
    _, tiers, regions = filters()
    return df[df["client_tier"].isin(tiers) & df["region"].isin(regions)]


def stop_if_empty(df, message=None):
    """Show a warning and stop the page when a filter combination leaves no rows."""
    if df.empty:
        st.warning(message or "No data for this selection. Pick at least one client "
                              "tier and one region in the sidebar.")
        st.stop()


# --- Formatting -------------------------------------------------------------

def bps(x):
    """Format basis points, n/a when missing."""
    return "n/a" if m.is_missing(x) else f"{x:.1f} bps"


def signed_money(x):
    """Money with an explicit + for gains, e.g. +$77.5M / -$778.0M."""
    if m.is_missing(x):
        return "n/a"
    return ("+" if x >= 0 else "") + m.money(x)


# --- Charts -----------------------------------------------------------------

def base_layout(fig, title, height=380, wrap=70):
    """Shared Plotly layout: insight title (wrapped, Plotly titles do not wrap), no clutter."""
    lines = textwrap.wrap(title, width=wrap)
    fig.update_layout(
        title={"text": "<br>".join(lines), "x": 0, "xanchor": "left", "font": {"size": 16}},
        height=height + 22 * (len(lines) - 1),
        margin={"l": 10, "r": 10, "t": 50 + 22 * len(lines), "b": 10},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.0, "x": 1, "xanchor": "right"},
        hoverlabel={"bgcolor": "white"},
    )
    return fig


def aum_trend(df, year, title):
    """Line chart: Ending AUM by month, selected year (accent) vs prior year (grey, dashed), from $0."""
    by_month = df.groupby("month", as_index=False)["ending_aum"].sum()   # within each month only
    by_month["year"] = by_month["month"].dt.year
    by_month["m"] = by_month["month"].dt.month

    fig = go.Figure()
    for y, colour, dash in [(year - 1, MUTED, "dash"), (year, ACCENT, "solid")]:
        d = by_month[by_month["year"] == y]
        if d.empty:
            continue
        fig.add_trace(go.Scatter(
            x=[MONTHS[i - 1] for i in d["m"]], y=d["ending_aum"] / 1e6,
            name=str(y), mode="lines+markers" if y == year else "lines",
            line={"color": colour, "dash": dash, "width": 3 if y == year else 2},
            hovertemplate=f"%{{x}} {y}: $%{{y:,.1f}}M<extra></extra>",
        ))
    fig.update_xaxes(categoryorder="array", categoryarray=MONTHS)
    fig.update_yaxes(rangemode="tozero", tickprefix="$", ticksuffix="M", tickformat=",.0f")
    return base_layout(fig, title)

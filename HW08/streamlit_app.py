"""Wildcat Capital Insights: entry point.

Run from the hw08/ folder:  streamlit run streamlit_app.py

1. page config   2. load the data once (cached)   3. shared sidebar filters
4. st.navigation runs the selected page from app_pages/
"""

import streamlit as st

from wildcat import data
from wildcat.ui import TIERS

st.set_page_config(page_title="Wildcat Capital Insights", page_icon=":material/insights:",
                   layout="wide")


@st.cache_data(show_spinner="Loading the Wildcat Capital data…")
def load_data():
    """Read the six CSVs once and keep the two aggregated tables in memory."""
    tables = data.load_tables()
    return data.build_monthly(tables), data.client_snapshots(tables)


monthly, clients = load_data()
# The pages read the tables from session state; they never touch the CSVs.
st.session_state["monthly"] = monthly
st.session_state["clients"] = clients

# --- Shared sidebar filters: every page, kept across pages by key= -----------
years = sorted(int(y) for y in monthly["year"].unique())
regions = sorted(monthly["region"].unique())
st.session_state["all_regions"] = regions

with st.sidebar:
    st.header("Filters")
    st.selectbox("Year", years, index=len(years) - 1, key="year")
    st.multiselect("Client tier", TIERS, default=TIERS, key="tiers")
    st.multiselect("Region", regions, default=regions, key="regions")
    st.caption("These filters apply to every page.")

pages = [
    st.Page("app_pages/growth_overview.py", title="Growth Overview",
            icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer",
            icon=":material/groups:"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer",
            icon=":material/person_search:"),
    st.Page("app_pages/about.py", title="About", icon=":material/info:"),
]
st.navigation(pages).run()

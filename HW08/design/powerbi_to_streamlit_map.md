# Power BI → Streamlit map

The design spec for the app is my Assignment 7 Power BI report (`HW07/dashboard/hw07.pbix`). The visual-by-visual map, with what was added and changed and why, is in [../spec.md](../spec.md#2-design-from-power-bi).

| Assignment 7 page | Screenshot | Streamlit page |
|---|---|---|
| Page 1: Growth Drivers | ![Growth Drivers](powerbi_page1_growth_drivers.png) | **Growth Overview**: insight title, 4 KPI cards, `go.Waterfall`, stacked bars by tier and by region, caveat |
| Page 2: Segment Detail (drill-through on client tier) | ![Segment Detail](powerbi_page2_segment_detail.png) | **Growth Overview** segment section (cards + AUM trend, driven by the Client tier filter); top 10 clients on the **Advisor Explorer** and **Client Explorer** |
| — | — | **Advisor Explorer** (new) |
| — | — | **Client Explorer** (new) |
| Caveat box + Assignment 6 measure definitions | — | **About** |

| Power BI element | Streamlit element |
|---|---|
| Card (with reference label) | `st.metric` (with `delta`) |
| Slicer | Sidebar widget with `key=` (`st.selectbox`, `st.multiselect`) |
| Chart | Plotly (`go.Waterfall`, `px.bar`, `px.line`) with `st.plotly_chart(width="stretch")` |
| Table (data bars) | `st.dataframe` + `st.column_config` (`ProgressColumn`, `NumberColumn`) |
| Report page | App page in `app_pages/`, registered with `st.Page` in `st.navigation` |
| Drill-through / edited interaction | Shared sidebar filter, stated in each page's caption |
| DAX measure | Function in `wildcat/metrics.py`, tested in `tests/test_metrics.py` |

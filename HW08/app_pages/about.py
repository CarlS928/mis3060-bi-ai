"""About: KPI definitions, data limitations and the audited AI-assisted summary."""

from pathlib import Path

import streamlit as st

from wildcat import ui

st.title("About this app")
ui.filter_caption()
st.markdown(
    "Wildcat Capital Insights rebuilds my Assignment 7 Power BI report (*Where did 2024 growth come "
    "from?*) as a web app, and adds an advisor and a client drill-down. Every number comes from "
    "`wildcat/metrics.py`, whose functions mirror the Assignment 6 measures and are tested against "
    "the verified Assignment 6 values in `tests/test_metrics.py`."
)

st.header("KPI definitions")
st.markdown("""
| KPI | Function | Definition | Kind |
|---|---|---|---|
| Ending AUM | `ending_aum` | Sum of AUM on the **last snapshot** in the selection (snapshots are dated the 1st of each month) | Balance: never added across months |
| Ending AUM LY | `growth_split` | Ending AUM of the same selection one year earlier; *n/a* for 2020 | Balance |
| AUM YoY % | `growth_split` | (Ending AUM − Ending AUM LY) ÷ Ending AUM LY | Rate |
| Net Flows | `net_flows` | Deposits − Withdrawals. Buys, sells, dividends and advisory-fee transactions are not flows | Flow: summed |
| Market Change | `growth_split` | (Ending AUM − Ending AUM LY) − Net Flows; *n/a* for 2020 | Flow (a derived change) |
| Organic Growth Rate | `growth_split` | Net Flows ÷ Ending AUM LY | Rate |
| Total Fees | `total_fees` | Sum of fees billed | Flow |
| Effective Fee Rate | `effective_fee_rate_bps` | Fees × 12 × 10,000 ÷ the AUM the fees were charged on (billed price) | Rate, from sums |
| Fee Yield | `fee_yield_bps` | Fees × 12 × 10,000 ÷ the sum of monthly AUM (revenue per dollar managed) | Rate, from sums |
| Ending Clients | `ending_clients` | Clients on the last snapshot | Balance |
| Avg AUM per Client | `avg_aum_per_client` | Ending AUM ÷ Ending Clients | Rate |
| AUM-Weighted Alpha | `weighted_alpha` | Σ(AUM × active alpha YTD) ÷ Σ AUM on the last snapshot, **suspect returns excluded** | Rate, weighted by AUM |
| Alpha Signal | `alpha_signal` | Outperforming ≥ +2%, Lagging ≤ −2%, otherwise In line | Label |
| Advisor gap vs firm | `growth_gap_flag` | Advisor AUM YoY % − firm AUM YoY % (same tiers, all regions); flagged at ±1.5 pts | Rate difference |

Rates are always rebuilt from sums of their parts, never averaged across rows. A first year with no
prior year shows *n/a*, never 0.
""")

st.header("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital is a teaching dataset (2,500 clients, 25 advisors, 2020–2024).
  The patterns are realistic, but no number describes a real firm.
- **Market Change is a residual, not a market return.** It is whatever part of the AUM change net
  flows do not explain, so it includes investment performance plus fees, dividends and other cash
  effects. In **2021–2023** it also absorbs AUM from clients who joined (310 in 2021, 343 in 2022) or
  left (175 in 2023) without a matching deposit or withdrawal record. **2024 had no joiners or
  leavers**, so its split is the cleanest. Compare Market Change across years with care.
- **Suspect returns.** 3,875 of 129,547 client-month snapshots have `is_return_suspect = 1`, with
  alphas up to +7,134%. They are excluded from every alpha in the app. On 1 Dec 2024 all 148 flagged
  rows are Retail clients; including them would lift Retail's 2024 alpha from 2.40% to 7.62%. When a
  client's last return of the year is suspect, their alpha is left blank instead of falling back to an
  earlier month.
- **Fees are not a complete billing record.** In 2024, 1,684 of 27,900 client-months (5.2% of AUM)
  have no fee row, so Fee Yield (43.2 bps) sits below the Effective Fee Rate (45.5 bps). The gaps
  are scattered across every tier and month, which looks like missing records, not fee waivers.
- **Client tier is the current tier.** A client who moved up a tier shows in their new tier for every
  year, so the app cannot show growth from tier migration.
- **Region is the advisor's region**, taken from the fact tables' own advisor, as in the Power BI model.
""")

st.header("2024 summary for the managing director")

# Static text from claude/md_summary.md (no live AI calls). The audit table in the
# same file traces each number to a metric function and a test or reconciliation row.
SUMMARY = Path(__file__).resolve().parent.parent / "claude" / "md_summary.md"
sections = SUMMARY.read_text(encoding="utf-8").split("\n## ")
summary = next(s for s in sections if s.startswith("Summary")).split("\n", 1)[1]
audit = next(s for s in sections if s.startswith("Audit table")).split("\n", 1)[1]

st.badge("AI-assisted · audited", icon=":material/verified:", color="blue")
st.markdown(summary.strip())
st.caption("Drafted by Claude from my verified 2024 values, then audited and edited. Every number is "
           "recomputed from `wildcat/metrics.py` by `claude/audit_summary.py`. All values are for "
           "2024, all tiers and regions, regardless of the sidebar filters.")
with st.expander("Audit table: each number → metric function → test or reconciliation row",
                 expanded=True):
    st.markdown(audit.strip())

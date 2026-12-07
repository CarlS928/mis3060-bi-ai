"""KPI functions for the Wildcat Capital Insights app. No Streamlit code in this file.

Each function takes an already-filtered table and returns one number, like one
DAX measure in the Assignment 6 library. Both tables from wildcat/data.py work:
  * build_monthly()     one row per month x client tier x advisor
  * client_snapshots()  one row per client x month (AUM and alpha measures only)

Patterns (Assignment 6, Part A):
  * last balance: Ending AUM, Ending Clients, AUM-Weighted Alpha use the LAST
    month in the selection that has snapshot rows (LASTNONBLANK), never a sum of months
  * flows: fees and net flows are summed over every month in the selection
  * rates: rebuilt from sums of their parts, never an average of stored rates
  * no prior year (2020): NaN, never 0
"""

import math

NAN = float("nan")

ALPHA_OUTPERFORM = 0.02   # AUM-weighted alpha >= +2.0 pts: "Outperforming"
ALPHA_LAG = -0.02         # AUM-weighted alpha <= -2.0 pts: "Lagging"; in between: "In line"
GROWTH_GAP_FLAG = 0.015   # advisor AUM YoY % this far (1.5 pts) above / below the firm: flagged


def is_missing(x):
    """True for None and NaN."""
    return x is None or (isinstance(x, float) and math.isnan(x))


def _divide(numerator, denominator):
    """numerator / denominator, or NaN when the denominator is 0 or missing (like DAX DIVIDE)."""
    if is_missing(numerator) or is_missing(denominator) or denominator == 0:
        return NAN
    return numerator / denominator


def last_month(df):
    """The last month in df that has snapshot rows (clients > 0), or None if there is none."""
    with_snapshots = df[df["clients"] > 0]
    if with_snapshots.empty:
        return None
    return with_snapshots["month"].max()


def _at_last_month(df):
    """The rows of df in its last month with snapshot rows (empty if there is none)."""
    month = last_month(df)
    if month is None:
        return df.iloc[0:0]
    return df[df["month"] == month]


# --- From ICE 13 ---------------------------------------------------------------

def ending_aum(df):
    """Sum of AUM in the last month of df that has snapshots (a balance: months are never added); NaN if none."""
    rows = _at_last_month(df)
    if rows.empty:
        return NAN
    return float(rows["ending_aum"].sum())


def total_fees(df):
    """Sum of fees charged over every month in df (a flow)."""
    return float(df["fees"].sum())


def net_flows(df):
    """Deposits minus withdrawals over every month in df (a flow; other transaction types excluded)."""
    return float(df["net_flows"].sum())


def effective_fee_rate_bps(df):
    """Annualized billed rate in bps: fees x 12 x 10,000 / sum of the AUM the fees were charged on."""
    return _divide(df["fees"].sum() * 12 * 10_000, df["fee_basis"].sum())


def money(x):
    """Format dollars as $12.73B, -$1.2M or $512K, with the sign first; n/a for a missing value."""
    if is_missing(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    a = abs(x)
    if a >= 1e9:
        return f"{sign}${a / 1e9:,.2f}B"
    if a >= 1e6:
        return f"{sign}${a / 1e6:,.1f}M"
    if a >= 1e3:
        return f"{sign}${a / 1e3:,.0f}K"
    return f"{sign}${a:,.0f}"


def pct(x, digits=1, signed=False):
    """Format a ratio as a percentage (0.1958 -> 19.6%); n/a for a missing value."""
    if is_missing(x):
        return "n/a"
    return f"{x:+.{digits}%}" if signed else f"{x:.{digits}%}"


# --- New in Assignment 8 -------------------------------------------------------

def ending_clients(df):
    """Number of clients in the last month of df that has snapshots (a balance, like Ending AUM)."""
    return int(_at_last_month(df)["clients"].sum())


def avg_aum_per_client(df):
    """Ending AUM / Ending Clients, both at the same last month."""
    return _divide(ending_aum(df), ending_clients(df))


def fee_yield_bps(df):
    """Revenue per dollar managed in bps: fees x 12 x 10,000 / sum of monthly AUM over the same months."""
    return _divide(df["fees"].sum() * 12 * 10_000, df["ending_aum"].sum())


def growth_split(df, year):
    """Ending AUM, LY, YoY %, Net Flows, Market Change = (AUM - AUM LY) - Net Flows, Organic Growth = Net Flows / AUM LY."""
    this_year = df[df["year"] == year]
    last_year = df[df["year"] == year - 1]

    aum = ending_aum(this_year)
    aum_ly = ending_aum(last_year)          # NaN for the first year (no prior year)
    flows = net_flows(this_year)
    change = aum - aum_ly                   # NaN when there is no prior year
    market = change - flows                 # NaN when there is no prior year

    return {
        "ending_aum": aum,
        "ending_aum_ly": aum_ly,
        "aum_change": change,
        "aum_yoy": _divide(change, aum_ly),
        "net_flows": flows,
        "market_change": market,
        "organic_growth": _divide(flows, aum_ly),
    }


def weighted_alpha(df):
    """AUM-weighted active alpha (YTD) at the last month: sum(aum x alpha) / sum(aum), suspect returns excluded."""
    # The last month is found from ALL snapshot rows first; suspects are dropped
    # only afterwards (through alpha_num / alpha_den). A selection whose last
    # month is all suspect returns NaN instead of falling back to an earlier month.
    rows = _at_last_month(df)
    return _divide(rows["alpha_num"].sum(), rows["alpha_den"].sum())


def alpha_signal(alpha):
    """'Outperforming' if alpha >= +2%, 'Lagging' if <= -2%, otherwise 'In line'; None when alpha is missing."""
    if is_missing(alpha):
        return None
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


def growth_gap_flag(gap):
    """'Ahead of firm' if advisor YoY − firm YoY >= +1.5 pts, 'Behind firm' if <= −1.5 pts, else 'In line'; 'n/a' if missing."""
    if is_missing(gap):
        return "n/a"
    if gap >= GROWTH_GAP_FLAG:
        return "Ahead of firm"
    if gap <= -GROWTH_GAP_FLAG:
        return "Behind firm"
    return "In line"

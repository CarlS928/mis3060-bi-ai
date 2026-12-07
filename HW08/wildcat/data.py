"""Data layer for the Wildcat Capital Insights app: load the CSVs and aggregate them.

No Streamlit code here. streamlit_app.py wraps these functions in @st.cache_data,
so the raw facts are read once per session and the pages only see the results.

Business rules (unchanged from ICE 13, the same as the Assignment 6 measures):
  * AUM is a balance: added across clients WITHIN a month, never across months
  * fees and flows are flows: they can be summed over any period
  * net flows are Deposits - Withdrawals only (buys, sells, dividends and
    advisory-fee transactions move money inside an account, not in or out)
  * rates are recomputed from sums in wildcat/metrics.py, never averaged
"""

from pathlib import Path

import pandas as pd

# data.py sits in hw08/wildcat/, so the data folder is one level up: hw08/data/wildcat
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

KEYS = ["month", "client_tier", "advisor_id"]

TABLES = ["dim_advisor", "dim_client", "dim_benchmark",
          "fact_portfolio_snapshot", "fact_fees", "fact_transactions"]

DATE_COLUMNS = {
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}


def _month(dates):
    """First day of the month of each date (snapshots are already dated the 1st)."""
    return dates.dt.to_period("M").dt.to_timestamp()


def load_tables(data_dir=DATA_DIR):
    """Read the six Wildcat Capital Clean CSVs into a dictionary of DataFrames."""
    tables = {}
    for name in TABLES:
        tables[name] = pd.read_csv(Path(data_dir) / f"{name}.csv",
                                   parse_dates=DATE_COLUMNS.get(name, []))

    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    clients = tables["dim_client"]
    clients["client"] = clients["first_name"] + " " + clients["last_name"]
    return tables


def build_monthly(tables):
    """One row per month x client_tier x advisor_id (4,500 rows) with AUM, fees, flows and alpha parts."""
    tiers = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots. AUM is a balance, so it is added across clients WITHIN one
    #    month only (month is one of the keys). Region comes through the fact's
    #    own advisor_id, as in the Power BI model.
    snap = tables["fact_portfolio_snapshot"].merge(tiers, on="client_id")
    snap["month"] = _month(snap["snapshot_date"])
    # Alpha parts: AUM-weighted, counting only rows whose return is not suspect.
    clean = snap["is_return_suspect"] == 0
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(clean, 0.0)
    snap["alpha_den"] = snap["aum"].where(clean, 0.0)
    aum = snap.groupby(KEYS).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
        alpha_num=("alpha_num", "sum"),
        alpha_den=("alpha_den", "sum"),
    ).reset_index()

    # b. Fees: the amount charged and the AUM it was charged on.
    fees = tables["fact_fees"].merge(tiers, on="client_id")
    fees["month"] = _month(fees["fee_date"])
    fee_sum = fees.groupby(KEYS).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    ).reset_index()

    # c. Transactions: deposits (+) and withdrawals (-) only.
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].merge(tiers, on="client_id")
    txn["month"] = _month(txn["txn_date"])
    txn["signed"] = txn["amount"].abs().where(txn["txn_type"] == "Deposit",
                                              -txn["amount"].abs())
    flows = txn.groupby(KEYS)["signed"].sum().rename("net_flows").reset_index()

    # d. Keep every row that appears in any of the three, and fill gaps with 0.
    monthly = (aum.merge(fee_sum, on=KEYS, how="outer")
                  .merge(flows, on=KEYS, how="outer"))
    number_cols = ["ending_aum", "clients", "alpha_num", "alpha_den",
                   "fees", "fee_basis", "net_flows"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = ["month", "year", "client_tier", "advisor_id", "advisor", "region",
               "ending_aum", "clients", "fees", "fee_basis", "net_flows",
               "alpha_num", "alpha_den"]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


def client_snapshots(tables):
    """One row per client per month: balance, returns and alpha, with client, advisor and benchmark names."""
    snap = tables["fact_portfolio_snapshot"].copy()
    snap["month"] = _month(snap["snapshot_date"])

    clients = tables["dim_client"][["client_id", "client", "client_tier", "risk_profile"]]
    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    benchmarks = (tables["dim_benchmark"][["benchmark_id", "name"]]
                  .rename(columns={"name": "benchmark"}))

    snap = (snap.merge(clients, on="client_id", how="left")
                .merge(advisors, on="advisor_id", how="left")   # the fact's advisor, as in build_monthly
                .merge(benchmarks, on="benchmark_id", how="left"))

    # The same column names as build_monthly, so the metric functions work on
    # this table too (Ending AUM, Ending Clients and AUM-Weighted Alpha of any
    # group of clients).
    clean = snap["is_return_suspect"] == 0
    snap["ending_aum"] = snap["aum"]
    snap["clients"] = 1
    snap["alpha_num"] = (snap["aum"] * snap["active_alpha_ytd"]).where(clean, 0.0)
    snap["alpha_den"] = snap["aum"].where(clean, 0.0)

    columns = ["month", "year", "client_id", "client", "client_tier", "risk_profile",
               "advisor_id", "advisor", "region", "benchmark", "account_type",
               "ending_aum", "clients", "return_ytd", "benchmark_return_ytd",
               "active_alpha_ytd", "is_return_suspect", "alpha_num", "alpha_den"]
    return (snap[columns].sort_values(["client_id", "month"])
            .reset_index(drop=True))


def client_year_summary(snapshots, year):
    """One row per client: balance and YTD returns at the client's last snapshot in `year`, plus last year's balance."""
    from wildcat import metrics  # local import: metrics never imports data

    this_year = snapshots[snapshots["year"] == year]
    if this_year.empty:
        return this_year.assign(ending_aum_ly=[], aum_yoy=[], alpha=[], alpha_signal=[],
                                suspect_months=[], active_at_year_end=[], status=[])
    # Each client's own last snapshot (a client who left mid-year keeps their
    # last balance here; that matches the per-client rows of the Power BI table).
    last = this_year.loc[this_year.groupby("client_id")["month"].idxmax()]

    prior = snapshots[snapshots["year"] == year - 1]
    prior_last = (prior.loc[prior.groupby("client_id")["month"].idxmax(), ["client_id", "ending_aum"]]
                  .rename(columns={"ending_aum": "ending_aum_ly"}))
    suspect = (this_year.groupby("client_id")["is_return_suspect"].sum()
               .rename("suspect_months").reset_index())

    out = last.merge(prior_last, on="client_id", how="left").merge(suspect, on="client_id")
    out["aum_yoy"] = out["ending_aum"] / out["ending_aum_ly"] - 1
    # Same formula as metrics.weighted_alpha() for one client: NaN when the last
    # snapshot's return is suspect (it is never replaced by an earlier month).
    out["alpha"] = (out["alpha_num"] / out["alpha_den"]).where(out["alpha_den"] > 0)
    out["alpha_signal"] = out["alpha"].map(metrics.alpha_signal)
    # A client whose last snapshot is before the year's last snapshot left during
    # the year. Their last balance is shown per client, but it is NOT part of
    # Ending AUM (a balance at one date): adding these rows up would repeat the
    # Assignment 6 Part C(a) SUMX trap.
    out["active_at_year_end"] = out["month"] == this_year["month"].max()
    out["status"] = out["month"].dt.strftime("Left after %b %Y").where(~out["active_at_year_end"], "Active")
    return out.sort_values("ending_aum", ascending=False).reset_index(drop=True)

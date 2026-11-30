"""Data layer for the Wildcat Capital Streamlit dashboard.

The page (app.py) never reads a CSV itself. It calls the functions in this file.
"""

from pathlib import Path

import pandas as pd

# The data folder sits next to this file: ice13/data/wildcat
DATA_DIR = Path(__file__).resolve().parent / "data" / "wildcat"

KEYS = ["month", "client_tier", "advisor_id"]


def load_tables():
    """Read the five CSVs we need and return them in a dictionary."""
    dates = {
        "fact_portfolio_snapshot": ["snapshot_date"],
        "fact_fees": ["fee_date"],
        "fact_transactions": ["txn_date"],
    }
    names = ["dim_client", "dim_advisor", "fact_portfolio_snapshot",
             "fact_fees", "fact_transactions"]

    tables = {}
    for name in names:
        tables[name] = pd.read_csv(DATA_DIR / f"{name}.csv",
                                   parse_dates=dates.get(name, []))

    advisors = tables["dim_advisor"]
    advisors["advisor"] = advisors["first_name"] + " " + advisors["last_name"]
    return tables


def build_monthly(tables):
    """One row per month x client_tier x advisor_id with AUM, fees and flows."""
    tiers = tables["dim_client"][["client_id", "client_tier"]]

    # a. Snapshots: AUM is a balance, so we add it across clients
    #    WITHIN one month only (month is part of the group).
    snap = tables["fact_portfolio_snapshot"].merge(tiers, on="client_id")
    snap["month"] = snap["snapshot_date"]
    aum = snap.groupby(KEYS).agg(
        ending_aum=("aum", "sum"),
        clients=("client_id", "nunique"),
    ).reset_index()

    # b. Fees: the amount charged and the AUM it was charged on.
    fees = tables["fact_fees"].merge(tiers, on="client_id")
    fees["month"] = fees["fee_date"]
    fee_sum = fees.groupby(KEYS).agg(
        fees=("amount", "sum"),
        fee_basis=("aum_basis", "sum"),
    ).reset_index()

    # c. Transactions: only deposits (+) and withdrawals (-).
    txn = tables["fact_transactions"]
    txn = txn[txn["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txn = txn.merge(tiers, on="client_id")
    txn["month"] = txn["txn_date"].dt.to_period("M").dt.to_timestamp()
    txn["signed"] = txn["amount"].abs().where(txn["txn_type"] == "Deposit",
                                              -txn["amount"].abs())
    flows = (txn.groupby(KEYS)["signed"].sum()
             .rename("net_flows").reset_index())

    # d. Put the three together, keep every row from any of them, fill gaps with 0.
    monthly = (aum.merge(fee_sum, on=KEYS, how="outer")
                  .merge(flows, on=KEYS, how="outer"))
    number_cols = ["ending_aum", "clients", "fees", "fee_basis", "net_flows"]
    monthly[number_cols] = monthly[number_cols].fillna(0)
    monthly["clients"] = monthly["clients"].astype(int)

    advisors = tables["dim_advisor"][["advisor_id", "advisor", "region"]]
    monthly = monthly.merge(advisors, on="advisor_id", how="left")
    monthly["year"] = monthly["month"].dt.year

    columns = ["month", "year", "client_tier", "advisor_id", "advisor", "region",
               "ending_aum", "clients", "fees", "fee_basis", "net_flows"]
    return monthly[columns].sort_values(KEYS).reset_index(drop=True)


# ---------------------------------------------------------------------------
# KPI functions. Each takes an already-filtered monthly table and returns one
# number, just like one DAX measure.
# ---------------------------------------------------------------------------

def ending_aum(df):
    """AUM in the LAST month of df that has AUM. A balance: never add months."""
    with_aum = df[df["ending_aum"] > 0]
    if with_aum.empty:
        return 0
    last_month = with_aum["month"].max()
    return with_aum.loc[with_aum["month"] == last_month, "ending_aum"].sum()


def total_fees(df):
    """Sum of fees charged."""
    return df["fees"].sum()


def net_flows(df):
    """Deposits minus withdrawals (already signed in build_monthly)."""
    return df["net_flows"].sum()


def effective_fee_rate_bps(df):
    """Annualized fee rate in basis points, recomputed from sums."""
    basis = df["fee_basis"].sum()
    if basis == 0:
        return float("nan")
    return df["fees"].sum() * 12 * 10_000 / basis


def money(x):
    """Format a number as $12.73B, $48.7M or $512K."""
    if abs(x) >= 1e9:
        return f"${x / 1e9:,.2f}B"
    if abs(x) >= 1e6:
        return f"${x / 1e6:,.1f}M"
    return f"${x / 1e3:,.0f}K"

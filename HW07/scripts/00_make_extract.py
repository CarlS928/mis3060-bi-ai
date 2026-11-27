"""HW7 Part A.5: build data/growth_extract.csv for prototyping the flows-vs-market split.

Reads only the released Wildcat Capital Clean CSVs (in ../HW05/), the same files the
Assignment 6 script reads. Nothing comes from Power BI.

Grain: one row per year x client tier x region (5 x 3 x 5 = 75 rows).

Region follows the Power BI model: fact_portfolio_snapshot[advisor_id] -> dim_advisor and
fact_transactions[advisor_id] -> dim_advisor. A check below confirms that every fact row's
advisor_id equals dim_client[advisor_id]. If it did not, the fact's own advisor_id would
still be used, because that is the relationship that filters the measures in Power BI.

Columns:
    year, client_tier, region
    ending_aum      balance: SUM(aum) on the December snapshot of the year (the snapshot
                    dated 1 December, the last one in the year)
    ending_aum_ly   balance: ending_aum of the same tier x region one year earlier;
                    blank for the first year in the data
    net_flows       flow: Deposits - Withdrawals summed over the calendar year
                    (same definition as the Net Flows measure)
    market_change   ending_aum - ending_aum_ly - net_flows; blank for the first year
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = HW_DIR.parent / "HW05"  # the released Wildcat Capital Clean CSVs
OUT_FILE = HW_DIR / "data" / "growth_extract.csv"


def load() -> dict[str, pd.DataFrame]:
    dates = pd.read_csv(DATA_DIR / "dim_date (1).csv", parse_dates=["date"])
    clients = pd.read_csv(DATA_DIR / "dim_client.csv")
    advisors = pd.read_csv(DATA_DIR / "dim_advisor (1).csv")
    snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    txns = pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"])

    # Every fact row must join to every dimension it is sliced by, or Power BI would put it
    # under a blank tier/region that this extract does not have.
    for name, df, dcol in [("snapshot", snap, "snapshot_date"), ("transactions", txns, "txn_date")]:
        assert df[dcol].isin(dates["date"]).all(), f"{name}: dates missing from dim_date"
        assert df["client_id"].isin(clients["client_id"]).all(), f"{name}: client_id missing from dim_client"
        assert df["advisor_id"].isin(advisors["advisor_id"]).all(), f"{name}: advisor_id missing from dim_advisor"
        client_adv = df["client_id"].map(clients.set_index("client_id")["advisor_id"])
        n_diff = int((client_adv != df["advisor_id"]).sum())
        print(f"{name}: {n_diff} rows where fact advisor_id differs from dim_client[advisor_id]")
    assert clients["client_tier"].notna().all(), "dim_client has a blank client_tier"
    assert advisors["region"].notna().all(), "dim_advisor has a blank region"

    return {"dates": dates, "clients": clients, "advisors": advisors, "snap": snap, "txns": txns}


def tag(df: pd.DataFrame, d: dict) -> pd.DataFrame:
    """Add client_tier (via client_id) and region (via the fact's own advisor_id)."""
    return (df.merge(d["clients"][["client_id", "client_tier"]], on="client_id", how="left", validate="m:1")
              .merge(d["advisors"][["advisor_id", "region"]], on="advisor_id", how="left", validate="m:1"))


def main() -> None:
    d = load()
    keys = ["year", "client_tier", "region"]

    # Full 75-row frame, so a tier x region with no data in some year still gets a row
    years = sorted(d["dates"]["date"].dt.year.unique())
    tiers = sorted(d["clients"]["client_tier"].unique())
    regions = sorted(d["advisors"]["region"].unique())
    grid = pd.MultiIndex.from_product([years, tiers, regions], names=keys).to_frame(index=False)

    # Balance: the December snapshot of each year (snapshots are dated the 1st of the month)
    snap = tag(d["snap"], d)
    dec = snap[snap["snapshot_date"].dt.month == 12].copy()
    dec["year"] = dec["snapshot_date"].dt.year
    assert dec.groupby("year")["snapshot_date"].nunique().eq(1).all(), "more than one December snapshot date"
    last_by_year = snap.groupby(snap["snapshot_date"].dt.year)["snapshot_date"].max()
    assert (last_by_year.dt.month == 12).all(), "a year's last snapshot is not in December"
    ending = dec.groupby(keys, as_index=False)["aum"].sum().rename(columns={"aum": "ending_aum"})

    # Flow: Deposits - Withdrawals over the calendar year (Net Flows measure)
    txns = tag(d["txns"], d)
    txns = txns[txns["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    txns["year"] = txns["txn_date"].dt.year
    txns["signed"] = txns["amount"].where(txns["txn_type"] == "Deposit", -txns["amount"])
    flows = txns.groupby(keys, as_index=False)["signed"].sum().rename(columns={"signed": "net_flows"})

    out = grid.merge(ending, on=keys, how="left").merge(flows, on=keys, how="left")

    # LY: the same tier x region one year earlier. Shift by joining on year - 1, not by row
    # position, so a missing year can never pull in the wrong balance.
    prior = out[keys + ["ending_aum"]].rename(columns={"ending_aum": "ending_aum_ly"})
    prior["year"] = prior["year"] + 1
    out = out.merge(prior, on=keys, how="left")

    out["market_change"] = out["ending_aum"] - out["ending_aum_ly"] - out["net_flows"]
    out = out[keys + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]
    out = out.sort_values(keys).reset_index(drop=True)

    # Checks
    assert len(out) == len(years) * len(tiers) * len(regions), "wrong row count"
    assert not out.duplicated(keys).any(), "duplicate grain rows"
    first = out["year"] == years[0]
    assert out.loc[first, ["ending_aum_ly", "market_change"]].isna().all().all()
    later = out[~first]
    holes = later[later[["ending_aum", "ending_aum_ly", "net_flows"]].isna().any(axis=1)]
    if not holes.empty:
        print("Warning: tier x region rows with a blank input after the first year:")
        print(holes.to_string(index=False))
    # The extract must add back to the firm-level December balance for each year
    firm = dec.groupby("year")["aum"].sum()
    assert (out.groupby("year")["ending_aum"].sum() - firm).abs().max() < 0.01

    OUT_FILE.parent.mkdir(exist_ok=True)
    out.to_csv(OUT_FILE, index=False, float_format="%.2f")
    print(f"{len(out)} rows -> {OUT_FILE.relative_to(HW_DIR)}")

    y = years[-1]
    print(f"\n{y} firm totals (sum of the {len(tiers) * len(regions)} rows):")
    print(out[out["year"] == y][["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]
          .sum().map("{:,.2f}".format).to_string())


if __name__ == "__main__":
    sys.exit(main())

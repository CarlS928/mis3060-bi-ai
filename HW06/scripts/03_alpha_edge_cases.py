"""HW6 Part D: pandas answers for AUM-Weighted Alpha edge cases, and the values that common wrong
versions of the measure would return. Used to judge Claude's DAX in claude/verification.md.

Reads only the released clean CSVs (../HW05/). Writes reports/alpha_edge_cases.csv.

Variants (all AUM-weighted unless stated):
  correct            last snapshot in the filter (found BEFORE the suspect filter), suspects excluded
  suspect_first      suspects removed first, THEN last snapshot found (wrong filter order)
  all_months         every snapshot in the filter, suspects excluded (ignores year-to-date)
  with_suspects      last snapshot, suspects included
  simple_mean        last snapshot, suspects excluded, unweighted mean
LASTDATE / ENDOFMONTH versions are not listed: snapshots fall on the 1st, so they return blank everywhere.
"""

from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = HW_DIR.parent / "HW05"
OUT_FILE = HW_DIR / "reports" / "alpha_edge_cases.csv"

snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
clients = pd.read_csv(DATA_DIR / "dim_client.csv")
snap = snap.merge(clients[["client_id", "client_tier"]], on="client_id")
NAN = float("nan")


def wavg(df):
    return NAN if df.empty or df["aum"].sum() == 0 else (df["aum"] * df["active_alpha_ytd"]).sum() / df["aum"].sum()


def at_last(df):
    return df[df["snapshot_date"] == df["snapshot_date"].max()] if not df.empty else df


def ok(df):
    return df[(df["is_return_suspect"] == 0) & df["active_alpha_ytd"].notna()]


def variants(df):
    last = at_last(df)
    return {
        "correct": wavg(ok(last)),
        "suspect_first": wavg(at_last(ok(df))),
        "all_months": wavg(ok(df)),
        "with_suspects": wavg(last),
        "simple_mean": ok(last)["active_alpha_ytd"].mean() if not ok(last).empty else NAN,
        "last_date": last["snapshot_date"].max().date() if not last.empty else None,
        "rows_at_last": len(last),
        "suspect_rows_at_last": int((last["is_return_suspect"] == 1).sum()),
        "ending_aum": last["aum"].sum(),
        "weight_aum": ok(last)["aum"].sum(),  # AUM of the non-suspect rows the measure weights by
    }


slices = {"All": snap}
for y in range(2020, 2025):
    slices[f"year={y}"] = snap[snap["snapshot_date"].dt.year == y]
for t in sorted(clients["client_tier"].unique()):
    slices[f"tier={t}|year=2024"] = snap[(snap["snapshot_date"].dt.year == 2024) & (snap["client_tier"] == t)]
slices["month=2024-06"] = snap[snap["snapshot_date"] == "2024-06-01"]

# A client whose final snapshot is flagged suspect: the correct measure must be BLANK for them,
# while the wrong filter order silently falls back to an earlier month.
final = snap.sort_values("snapshot_date").groupby("client_id").tail(1)
flagged = final[final["is_return_suspect"] == 1].sort_values("aum", ascending=False)
if not flagged.empty:
    cid = int(flagged.iloc[0]["client_id"])
    slices[f"client={cid}"] = snap[snap["client_id"] == cid]
# A client who left the firm: the measure must read their own last snapshot, not blank
gone = final[final["snapshot_date"] < snap["snapshot_date"].max()].sort_values("aum", ascending=False)
cid = int(gone.iloc[0]["client_id"])
slices[f"client={cid} (departed)"] = snap[snap["client_id"] == cid]

rows = [{"slice": k, **variants(v)} for k, v in slices.items()]
out = pd.DataFrame(rows)
OUT_FILE.parent.mkdir(exist_ok=True)
out.to_csv(OUT_FILE, index=False)
pd.set_option("display.width", 200)
print(out.to_string(index=False))

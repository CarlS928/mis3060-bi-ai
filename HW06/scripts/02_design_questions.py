"""HW6 Part C: pandas evidence for the four design questions.

Reads only the released Wildcat Capital Clean CSVs (in ../HW05/) and writes
reports/design_questions.csv (question, item, value, note). Every number quoted
in powerbi/measures.md, Part C, comes from this file.
"""

from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = HW_DIR.parent / "HW05"
OUT_FILE = HW_DIR / "reports" / "design_questions.csv"

snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
fees = pd.read_csv(DATA_DIR / "fact_fees.csv", parse_dates=["fee_date"])
txns = pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"])
clients = pd.read_csv(DATA_DIR / "dim_client.csv")

out = []


def add(q, item, value, note=""):
    out.append({"question": q, "item": item, "value": value, "note": note})


def weighted_alpha(df):
    return (df["aum"] * df["active_alpha_ytd"]).sum() / df["aum"].sum()


LAST = snap["snapshot_date"].max()  # 2024-12-01

# ---------------------------------------------------------------- (a) SUMX over clients
firm = snap.loc[snap["snapshot_date"] == LAST, "aum"].sum()
# SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] ): each client at ITS OWN last snapshot
own_last = snap.sort_values("snapshot_date").groupby("client_id").tail(1)
sumx = own_last["aum"].sum()
gone = own_last[own_last["snapshot_date"] < LAST]
add("a", "Ending AUM (firm last snapshot)", firm, f"sum of aum on {LAST.date()}")
add("a", "SUMX over clients of [Ending AUM]", sumx, "each client's balance at their own last snapshot")
add("a", "Difference", sumx - firm)
add("a", "Clients whose last snapshot is before 2024-12-01", len(gone))
add("a", "Their last balances", gone["aum"].sum(), "equals the difference")
add("a", "...of which last seen in 2022", int((gone["snapshot_date"].dt.year == 2022).sum()))
add("a", "...of which last seen in 2023", int((gone["snapshot_date"].dt.year == 2023).sum()))
add("a", "dim_client rows with is_active = False", int((~clients["is_active"]).sum()))
assert abs((sumx - firm) - gone["aum"].sum()) < 0.01

# ---------------------------------------------------------------- (b) Fee Yield vs Effective Fee Rate
s24 = snap[snap["snapshot_date"].dt.year == 2024]
f24 = fees[fees["fee_date"].dt.year == 2024]
fee_total = f24["amount"].sum()
fee_yield = fee_total * 12 * 10000 / s24["aum"].sum()
efr = fee_total * 12 * 10000 / f24["aum_basis"].sum()
add("b", "2024 Total Fees", fee_total)
add("b", "2024 sum of snapshot aum (Fee Yield denominator)", s24["aum"].sum())
add("b", "2024 sum of fee aum_basis (Effective Fee Rate denominator)", f24["aum_basis"].sum())
add("b", "Fee Yield (bps)", fee_yield)
add("b", "Effective Fee Rate (bps)", efr)

m = s24.merge(f24, left_on=["client_id", "snapshot_date"], right_on=["client_id", "fee_date"],
              how="left", indicator=True)
billed, unbilled = m[m["_merge"] == "both"], m[m["_merge"] == "left_only"]
add("b", "2024 client-months in snapshot", len(m))
add("b", "...with a fee row", len(billed))
add("b", "...with NO fee row", len(unbilled))
add("b", "AUM in client-months with no fee row", unbilled["aum"].sum())
add("b", "Share of 2024 AUM with no fee row", unbilled["aum"].sum() / s24["aum"].sum())
add("b", "Fee Yield / Effective Fee Rate", fee_yield / efr, "= 1 - share with no fee row")
add("b", "Max |aum - aum_basis| where a fee row exists", (billed["aum"] - billed["aum_basis"]).abs().max(),
    "the two denominators agree row by row")
add("b", "Fee rows per client-month (max)", int(f24.groupby(["client_id", "fee_date"]).size().max()))
add("b", "Clients with a fee row in 2024", f24["client_id"].nunique())
add("b", "Clients in the 2024 snapshot", s24["client_id"].nunique())
for k, v in unbilled.groupby("client_id").size().value_counts().sort_index().items():
    add("b", f"Clients missing {k} fee month(s) in 2024", int(v))
for mo, v in unbilled["snapshot_date"].dt.month.value_counts().sort_index().items():
    add("b", f"Missing fee rows, 2024 month {mo}", int(v))
tier_miss = (unbilled.merge(clients, on="client_id").groupby("client_tier")["aum"].sum()
             / s24.merge(clients, on="client_id").groupby("client_tier")["aum"].sum())
for tier, v in tier_miss.items():
    add("b", f"Share of {tier} 2024 AUM with no fee row", v)
for acct, v in unbilled["account_type"].value_counts().items():
    add("b", f"Missing fee rows, account type {acct}", int(v))
adv = txns[(txns["txn_type"] == "Advisory Fee") & (txns["txn_date"].dt.year == 2024)]
add("b", "2024 'Advisory Fee' amount in fact_transactions", adv["amount"].sum(),
    "a second fee record that does not agree with fact_fees")
adv_months = set(zip(adv["client_id"], adv["txn_date"].dt.to_period("M")))
hit = sum((c, d.to_period("M")) in adv_months for c, d in zip(unbilled["client_id"], unbilled["snapshot_date"]))
add("b", "Missing fee months that do have an 'Advisory Fee' transaction", hit)
for y in range(2020, 2025):
    sy = snap[snap["snapshot_date"].dt.year == y]
    fy = fees[fees["fee_date"].dt.year == y]
    my = sy.merge(fy, left_on=["client_id", "snapshot_date"], right_on=["client_id", "fee_date"], how="left")
    add("b", f"Share of {y} AUM with no fee row", my.loc[my["amount"].isna(), "aum"].sum() / sy["aum"].sum())

# ---------------------------------------------------------------- (c) Alpha at the last snapshot
last = snap[snap["snapshot_date"] == LAST]
ok, sus = last[last["is_return_suspect"] == 0], last[last["is_return_suspect"] == 1]
add("c", "Rows at last snapshot", len(last))
add("c", "...suspect rows", len(sus))
add("c", "Suspect rows' AUM", sus["aum"].sum())
add("c", "Suspect rows' share of AUM", sus["aum"].sum() / last["aum"].sum())
add("c", "AUM-Weighted Alpha (suspects excluded) = the measure", weighted_alpha(ok))
add("c", "Simple mean alpha (suspects excluded)", ok["active_alpha_ytd"].mean())
add("c", "AUM-weighted alpha (suspects INCLUDED)", weighted_alpha(last))
add("c", "Simple mean alpha (suspects INCLUDED)", last["active_alpha_ytd"].mean())
add("c", "Max alpha, non-suspect rows", ok["active_alpha_ytd"].max())
add("c", "Min alpha, non-suspect rows", ok["active_alpha_ytd"].min())
add("c", "Max alpha, suspect rows", sus["active_alpha_ytd"].max())
add("c", "Min alpha, suspect rows", sus["active_alpha_ytd"].min())
add("c", "Median alpha, suspect rows", sus["active_alpha_ytd"].median())
s24ok = s24[s24["is_return_suspect"] == 0]
add("c", "WRONG: weighted alpha over all 12 snapshots of 2024", weighted_alpha(s24ok),
    "mixes January YTD with December YTD")
for mo, g in s24ok.groupby(s24ok["snapshot_date"].dt.month):
    add("c", f"Weighted alpha at 2024-{mo:02d} snapshot (YTD so far)", weighted_alpha(g))

# ---------------------------------------------------------------- (d) Organic growth by tier, 2024
t24 = txns[txns["txn_date"].dt.year == 2024].merge(clients, on="client_id")
sc = snap.merge(clients, on="client_id")
first_seen = snap.groupby("client_id")["snapshot_date"].min()
last_seen = snap.groupby("client_id")["snapshot_date"].max()
for tier in sorted(clients["client_tier"].unique()):
    tt = t24[t24["client_tier"] == tier]
    dep = tt.loc[tt["txn_type"] == "Deposit", "amount"].sum()
    wd = tt.loc[tt["txn_type"] == "Withdrawal", "amount"].sum()
    e23 = sc.loc[(sc["client_tier"] == tier) & (sc["snapshot_date"] == "2023-12-01"), "aum"].sum()
    e24 = sc.loc[(sc["client_tier"] == tier) & (sc["snapshot_date"] == LAST), "aum"].sum()
    net, chg = dep - wd, e24 - e23
    add("d", f"{tier}: deposits", dep)
    add("d", f"{tier}: withdrawals", wd)
    add("d", f"{tier}: net flows", net)
    add("d", f"{tier}: Ending AUM 2023", e23)
    add("d", f"{tier}: Ending AUM 2024", e24)
    add("d", f"{tier}: AUM change", chg)
    add("d", f"{tier}: Organic Growth Rate", net / e23)
    add("d", f"{tier}: AUM YoY %", chg / e23)
    add("d", f"{tier}: non-flow growth (YoY % - organic)", (chg - net) / e23, "market, dividends, fees, other")
    add("d", f"{tier}: share of AUM change from net flows", net / chg)
    add("d", f"{tier}: share of firm Ending AUM 2024", e24 / snap.loc[snap["snapshot_date"] == LAST, "aum"].sum())
add("d", "Clients first seen in 2024", int((first_seen.dt.year == 2024).sum()))
add("d", "Clients last seen between 2023-12-01 and 2024-11-01", int(((last_seen >= "2023-12-01") & (last_seen < LAST)).sum()))

OUT_FILE.parent.mkdir(exist_ok=True)
pd.DataFrame(out).to_csv(OUT_FILE, index=False)
print(f"{len(out)} rows -> {OUT_FILE.relative_to(HW_DIR)}")

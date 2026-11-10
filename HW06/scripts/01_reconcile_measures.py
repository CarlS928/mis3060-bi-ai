"""HW6 Part B: reconcile every Power BI measure to an independent pandas calculation.

The pandas side reads only the released Wildcat Capital Clean CSVs (in ../HW05/).
It never reads anything from Power BI. The Power BI side is read from
reports/powerbi_values.csv (columns: measure, slice, value), exported with the
query in powerbi/export_queries.md.

Output: reports/measure_reconciliation.csv
    measure, slice, powerbi_value, pandas_value, abs_diff, match

Each pandas function copies the DAX filter context of its measure:
  * a "slice" is a date window (from dim_date) plus a set of clients (from dim_client)
  * last-balance measures use the last snapshot date that has rows inside the slice (LASTNONBLANK)
  * LY / PM shift the date window back one year / one month (SAMEPERIODLASTYEAR / DATEADD),
    keeping only dates that exist in dim_date
"""

from __future__ import annotations

import csv
import io
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = HW_DIR.parent / "HW05"  # the released Wildcat Capital Clean CSVs
PBI_FILE = HW_DIR / "reports" / "powerbi_values.csv"
OUT_FILE = HW_DIR / "reports" / "measure_reconciliation.csv"

CURRENCY_TOL = 0.01
RATIO_TOL = 0.0001

CURRENCY = {
    "AUM (naive SUM)", "Ending AUM", "Avg AUM per Client", "Ending AUM LY",
    "Ending AUM PM", "Avg Monthly AUM", "Total Fees", "Net Flows",
}
COUNT = {"Ending Clients"}
TEXT = {"Alpha Signal"}
# everything else (%, bps, shares) is a ratio


# --------------------------------------------------------------------------- data
def load() -> dict[str, pd.DataFrame]:
    dates = pd.read_csv(DATA_DIR / "dim_date (1).csv", parse_dates=["date"])
    clients = pd.read_csv(DATA_DIR / "dim_client.csv")
    snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    fees = pd.read_csv(DATA_DIR / "fact_fees.csv", parse_dates=["fee_date"])
    txns = pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"])

    # Every fact row must reach dim_date and dim_client, or Power BI would put it in a blank row
    # that no slice below covers. Stop rather than reconcile against a different population.
    for name, df, dcol in [("snapshot", snap, "snapshot_date"), ("fees", fees, "fee_date"),
                           ("transactions", txns, "txn_date")]:
        assert df[dcol].isin(dates["date"]).all(), f"{name}: dates missing from dim_date"
        assert df["client_id"].isin(clients["client_id"]).all(), f"{name}: client_id missing from dim_client"

    return {"dates": dates, "clients": clients, "snap": snap, "fees": fees, "txns": txns}


@dataclass(frozen=True)
class Slice:
    label: str
    dates: frozenset  # dim_date[date] values visible in the filter context
    clients: frozenset  # dim_client[client_id] values visible in the filter context


def make_slice(d, label, date_mask=None, tier=None) -> Slice:
    dates = d["dates"]["date"] if date_mask is None else d["dates"].loc[date_mask, "date"]
    cl = d["clients"] if tier is None else d["clients"][d["clients"]["client_tier"] == tier]
    return Slice(label, frozenset(dates), frozenset(cl["client_id"]))


def shift(d, s: Slice, years=0, months=0) -> Slice:
    """SAMEPERIODLASTYEAR / DATEADD: move every date back, keep the ones that exist in dim_date."""
    offset = pd.DateOffset(years=years, months=months)
    moved = {dt + offset for dt in s.dates}  # DateOffset clips 31 Dec -> 30 Nov, like DATEADD
    valid = moved & set(d["dates"]["date"])
    return Slice(s.label, frozenset(valid), s.clients)


def rows(d, table, date_col, s: Slice) -> pd.DataFrame:
    df = d[table]
    return df[df[date_col].isin(s.dates) & df["client_id"].isin(s.clients)]


# ----------------------------------------------------------------------- measures
NAN = float("nan")


def last_snapshot(d, s):
    """Rows at the last snapshot date with data in the slice (LASTNONBLANK). Empty if none."""
    snap = rows(d, "snap", "snapshot_date", s)
    if snap.empty:
        return snap
    return snap[snap["snapshot_date"] == snap["snapshot_date"].max()]


def ending_aum(d, s):
    last = last_snapshot(d, s)
    return NAN if last.empty else last["aum"].sum()


def ending_clients(d, s):
    last = last_snapshot(d, s)
    return NAN if last.empty else float(last["client_id"].nunique())


def divide(a, b):
    """DAX DIVIDE without a third argument: blank on a blank or zero denominator."""
    if pd.isna(a) or pd.isna(b) or b == 0:
        return NAN
    return a / b


def naive_sum(d, s):
    snap = rows(d, "snap", "snapshot_date", s)
    return NAN if snap.empty else snap["aum"].sum()


def total_fees(d, s):
    f = rows(d, "fees", "fee_date", s)
    return NAN if f.empty else f["amount"].sum()


def net_flows(d, s):
    t = rows(d, "txns", "txn_date", s)
    dep = t.loc[t["txn_type"] == "Deposit", "amount"].sum()
    wd = t.loc[t["txn_type"] == "Withdrawal", "amount"].sum()
    return NAN if t[t["txn_type"].isin(["Deposit", "Withdrawal"])].empty else dep - wd


def avg_monthly_aum(d, s):
    snap = rows(d, "snap", "snapshot_date", s)
    return divide(snap["aum"].sum(), snap["snapshot_date"].nunique()) if not snap.empty else NAN


def fee_yield_bps(d, s):
    return divide(total_fees(d, s) * 12 * 10000, naive_sum(d, s))


def aum_weighted_alpha(d, s):
    last = last_snapshot(d, s)  # last date found before the suspect filter, as in the DAX
    ok = last[(last["is_return_suspect"] == 0) & last["active_alpha_ytd"].notna()]
    if ok.empty:
        return NAN
    return divide((ok["aum"] * ok["active_alpha_ytd"]).sum(), ok["aum"].sum())


def alpha_signal(d, s):
    a = aum_weighted_alpha(d, s)
    if pd.isna(a):
        return ""
    if a >= 0.02:
        return "Outperforming"
    if a <= -0.02:
        return "Lagging"
    return "In line"


def top10_share(d, s):
    last = last_snapshot(d, s)
    if last.empty:
        return NAN
    by_client = last.groupby("client_id")["aum"].sum()
    # TOPN keeps every client tied at 10th place; rank(method="min") does the same
    top = by_client[by_client.rank(method="min", ascending=False) <= 10]
    return divide(top.sum(), by_client.sum())


def ly(d, s):
    return shift(d, s, years=-1)


def pm(d, s):
    return shift(d, s, months=-1)


MEASURES = {
    "AUM (naive SUM)": naive_sum,
    "Total Fees": total_fees,
    "Net Flows": net_flows,
    "Ending AUM": ending_aum,
    "Ending Clients": ending_clients,
    "Avg AUM per Client": lambda d, s: divide(ending_aum(d, s), ending_clients(d, s)),
    "Ending AUM LY": lambda d, s: ending_aum(d, ly(d, s)),
    "AUM YoY %": lambda d, s: divide(ending_aum(d, s) - ending_aum(d, ly(d, s)), ending_aum(d, ly(d, s))),
    "Ending AUM PM": lambda d, s: ending_aum(d, pm(d, s)),
    "AUM MoM %": lambda d, s: divide(ending_aum(d, s) - ending_aum(d, pm(d, s)), ending_aum(d, pm(d, s))),
    "Avg Monthly AUM": avg_monthly_aum,
    "Fee Yield (bps)": fee_yield_bps,
    "Organic Growth Rate": lambda d, s: divide(net_flows(d, s), ending_aum(d, ly(d, s))),
    "AUM-Weighted Alpha": aum_weighted_alpha,
    "Alpha Signal": alpha_signal,
    "Top 10 Client Share": top10_share,
}

# Which measures go with which slices (assignment Part B coverage, plus naive SUM by year)
BY_YEAR = ["AUM (naive SUM)", "Ending AUM", "Ending AUM LY", "AUM YoY %", "Avg Monthly AUM",
           "Fee Yield (bps)", "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal"]
BY_TIER_2024 = ["Ending AUM", "Avg AUM per Client", "Ending AUM LY", "AUM YoY %", "Fee Yield (bps)",
                "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share"]
DEC_2024 = ["Ending AUM", "Ending AUM PM", "AUM MoM %"]


def pandas_values(d) -> pd.DataFrame:
    jobs = [(make_slice(d, "All"), list(MEASURES))]
    year = d["dates"]["date"].dt.year
    for y in sorted(year.unique()):
        jobs.append((make_slice(d, f"year={y}", year == y), BY_YEAR))
    for tier in sorted(d["clients"]["client_tier"].dropna().unique()):
        jobs.append((make_slice(d, f"tier={tier}|year=2024", year == 2024, tier), BY_TIER_2024))
    dec = (year == 2024) & (d["dates"]["date"].dt.month == 12)
    jobs.append((make_slice(d, "month=2024-12", dec), DEC_2024))

    out = [{"measure": m, "slice": s.label, "pandas_value": MEASURES[m](d, s)}
           for s, names in jobs for m in names]
    return pd.DataFrame(out)


# ------------------------------------------------------------------ power bi side
def read_powerbi() -> pd.DataFrame:
    if not PBI_FILE.exists():
        sys.exit(f"Missing {PBI_FILE.relative_to(HW_DIR)}: export it with powerbi/export_queries.md first.")
    text = PBI_FILE.read_text(encoding="utf-8-sig")
    # The DAX query view grid copies as tab-separated text; accept that or a real CSV
    delim = "\t" if text.splitlines()[0].count("\t") >= 2 else ","
    df = pd.read_csv(io.StringIO(text), sep=delim, dtype=str, keep_default_na=False, quoting=csv.QUOTE_MINIMAL)
    # DAX query view names columns "[measure]"; strip brackets and spaces
    df.columns = [c.strip().strip("[]").strip().lower() for c in df.columns]
    missing = {"measure", "slice", "value"} - set(df.columns)
    if missing:
        sys.exit(f"{PBI_FILE.name} needs columns measure, slice, value; missing {sorted(missing)}")
    df = df[["measure", "slice", "value"]].apply(lambda col: col.str.strip())
    dups = df[df.duplicated(["measure", "slice"], keep=False)]
    if not dups.empty:
        sys.exit(f"Duplicate measure/slice rows in {PBI_FILE.name}:\n{dups}")
    return df.rename(columns={"value": "powerbi_value"})


def to_number(v):
    if isinstance(v, float):
        return v
    v = str(v).strip().replace(",", "").replace("$", "")
    if v == "":
        return NAN
    pct = v.endswith("%")
    n = float(v.rstrip("%"))
    return n / 100 if pct else n


# ----------------------------------------------------------------------- compare
def compare(row):
    m = row["measure"]
    pbi, pdv = row["powerbi_value"], row["pandas_value"]
    if pd.isna(pbi) and not isinstance(pbi, str):  # measure/slice not exported from Power BI
        return pd.Series({"abs_diff": NAN, "match": False})
    if m in TEXT:
        return pd.Series({"abs_diff": NAN, "match": str(pbi).strip() == str(pdv).strip()})
    a, b = to_number(pbi), to_number(pdv)
    if math.isnan(a) and math.isnan(b):  # both blank, e.g. AUM YoY % for 2020
        return pd.Series({"abs_diff": 0.0, "match": True})
    if math.isnan(a) or math.isnan(b):
        return pd.Series({"abs_diff": NAN, "match": False})
    diff = abs(a - b)
    tol = CURRENCY_TOL if m in CURRENCY | COUNT else RATIO_TOL
    return pd.Series({"abs_diff": diff, "match": diff <= tol})


def main():
    d = load()
    pdv = pandas_values(d)
    pbi = read_powerbi()

    rec = pdv.merge(pbi, on=["measure", "slice"], how="outer", indicator=True)
    extra = rec[rec["_merge"] == "right_only"]
    if not extra.empty:
        print("Rows in powerbi_values.csv with no pandas twin (check measure/slice spelling):")
        print(extra[["measure", "slice"]].to_string(index=False))
    rec = rec[rec["_merge"] != "right_only"].drop(columns="_merge")

    rec[["abs_diff", "match"]] = rec.apply(compare, axis=1)
    rec = rec[["measure", "slice", "powerbi_value", "pandas_value", "abs_diff", "match"]]
    OUT_FILE.parent.mkdir(exist_ok=True)
    rec.to_csv(OUT_FILE, index=False)  # full precision: no float_format rounding

    n, ok = len(rec), int(rec["match"].sum())
    print(f"{ok} of {n} rows match -> {OUT_FILE.relative_to(HW_DIR)}")
    bad = rec[~rec["match"]]
    if not bad.empty:
        print(bad.to_string(index=False))
        sys.exit(1)


if __name__ == "__main__":
    main()

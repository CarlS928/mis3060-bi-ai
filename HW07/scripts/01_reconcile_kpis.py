"""HW7 Part D: reconcile every 2024 dashboard number to an independent pandas calculation.

Extends the Assignment 6 script (HW06/scripts/01_reconcile_measures.py). The pandas side reads
only the released Wildcat Capital Clean CSVs in ../HW05/ and never reads anything from Power BI.

Coverage (year 2024):
  * Page 1 cards at the firm level: Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate
    (+ Ending AUM LY, the base of YoY, Market Change and the waterfall)
  * The flows / market split for each client tier and each region: Ending AUM, Ending AUM LY,
    Net Flows, Market Change, Organic Growth Rate (tooltip)
  * Page 2 cards for one tier (UHNW): Ending AUM, Ending Clients, Avg AUM per Client,
    Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal

Usage:
  python scripts/01_reconcile_kpis.py --write-query   # writes dashboard/export_powerbi_values.dax
  (run that query against the model -> reports/powerbi_values.csv: measure, slice, value)
  python scripts/01_reconcile_kpis.py                 # -> reports/kpi_reconciliation.csv

Output columns and tolerances are the same as Assignment 6:
  measure, slice, powerbi_value, pandas_value, abs_diff, match
  currency and counts: 0.01 · ratios, %, bps: 0.0001 · text: exact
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
OUT_FILE = HW_DIR / "reports" / "kpi_reconciliation.csv"
QUERY_FILE = HW_DIR / "dashboard" / "export_powerbi_values.dax"

YEAR = 2024
DETAIL_TIER = "UHNW"  # the tier whose Page 2 cards are reconciled

CURRENCY_TOL = 0.01
RATIO_TOL = 0.0001
CURRENCY = {"Ending AUM", "Ending AUM LY", "Net Flows", "Market Change", "Avg AUM per Client"}
COUNT = {"Ending Clients"}
TEXT = {"Alpha Signal"}
NAN = float("nan")


# --------------------------------------------------------------------------- data
def load() -> dict[str, pd.DataFrame]:
    dates = pd.read_csv(DATA_DIR / "dim_date (1).csv", parse_dates=["date"])
    clients = pd.read_csv(DATA_DIR / "dim_client.csv")
    advisors = pd.read_csv(DATA_DIR / "dim_advisor (1).csv")
    snap = pd.read_csv(DATA_DIR / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    fees = pd.read_csv(DATA_DIR / "fact_fees.csv", parse_dates=["fee_date"])
    txns = pd.read_csv(DATA_DIR / "fact_transactions.csv", parse_dates=["txn_date"])
    # Every fact row must reach each dimension it is sliced by, or Power BI would put it in a
    # blank member that no slice below covers.
    for name, df, dcol in [("snapshot", snap, "snapshot_date"), ("fees", fees, "fee_date"),
                           ("transactions", txns, "txn_date")]:
        assert df[dcol].isin(dates["date"]).all(), f"{name}: dates missing from dim_date"
        assert df["client_id"].isin(clients["client_id"]).all(), f"{name}: client_id missing from dim_client"
        assert df["advisor_id"].isin(advisors["advisor_id"]).all(), f"{name}: advisor_id missing from dim_advisor"
    return {"dates": dates, "clients": clients, "advisors": advisors, "snap": snap, "fees": fees, "txns": txns}


@dataclass(frozen=True)
class Slice:
    """A filter context: visible dates, clients (dim_client) and advisors (dim_advisor).

    Region filters dim_advisor, which reaches each fact table through the fact's own advisor_id,
    exactly as the model's relationships do.
    """
    label: str
    dates: frozenset
    clients: frozenset
    advisors: frozenset
    tier: str | None = None
    region: str | None = None


def make_slice(d, tier=None, region=None) -> Slice:
    dates = d["dates"].loc[d["dates"]["date"].dt.year == YEAR, "date"]
    cl = d["clients"] if tier is None else d["clients"][d["clients"]["client_tier"] == tier]
    adv = d["advisors"] if region is None else d["advisors"][d["advisors"]["region"] == region]
    parts = ([f"tier={tier}"] if tier else []) + ([f"region={region}"] if region else []) + [f"year={YEAR}"]
    return Slice("|".join(parts), frozenset(dates), frozenset(cl["client_id"]), frozenset(adv["advisor_id"]),
                 tier, region)


def shift_year(d, s: Slice, years=-1) -> Slice:
    """SAMEPERIODLASTYEAR: move every visible date back, keep the dates that exist in dim_date."""
    moved = {dt + pd.DateOffset(years=years) for dt in s.dates}
    valid = moved & set(d["dates"]["date"])
    return Slice(s.label, frozenset(valid), s.clients, s.advisors, s.tier, s.region)


def rows(d, table, date_col, s: Slice) -> pd.DataFrame:
    df = d[table]
    return df[df[date_col].isin(s.dates) & df["client_id"].isin(s.clients) & df["advisor_id"].isin(s.advisors)]


# ----------------------------------------------------------------------- measures
def divide(a, b):
    """DAX DIVIDE without a third argument: blank on a blank or zero denominator."""
    if pd.isna(a) or pd.isna(b) or b == 0:
        return NAN
    return a / b


def last_snapshot(d, s):
    """Rows at the last snapshot date with data in the slice (LASTNONBLANK). Empty if none."""
    snap = rows(d, "snap", "snapshot_date", s)
    return snap if snap.empty else snap[snap["snapshot_date"] == snap["snapshot_date"].max()]


def ending_aum(d, s):
    last = last_snapshot(d, s)
    return NAN if last.empty else last["aum"].sum()


def ending_clients(d, s):
    last = last_snapshot(d, s)
    return NAN if last.empty else float(last["client_id"].nunique())


def net_flows(d, s):
    t = rows(d, "txns", "txn_date", s)
    t = t[t["txn_type"].isin(["Deposit", "Withdrawal"])]
    if t.empty:
        return NAN
    return t.loc[t["txn_type"] == "Deposit", "amount"].sum() - t.loc[t["txn_type"] == "Withdrawal", "amount"].sum()


def ending_aum_ly(d, s):
    return ending_aum(d, shift_year(d, s))


def market_change(d, s):
    ly = ending_aum_ly(d, s)
    return NAN if pd.isna(ly) else (ending_aum(d, s) - ly) - net_flows(d, s)


def fee_yield_bps(d, s):
    fees = rows(d, "fees", "fee_date", s)["amount"]
    aum = rows(d, "snap", "snapshot_date", s)["aum"]
    if fees.empty:
        return NAN
    return divide(fees.sum() * 12 * 10000, aum.sum() if not aum.empty else NAN)


def aum_weighted_alpha(d, s):
    last = last_snapshot(d, s)  # last date is found before the suspect filter, as in the DAX
    ok = last[(last["is_return_suspect"] == 0) & last["active_alpha_ytd"].notna()]
    if ok.empty:
        return NAN
    return divide((ok["aum"] * ok["active_alpha_ytd"]).sum(), ok["aum"].sum())


def alpha_signal(d, s):
    a = aum_weighted_alpha(d, s)
    if pd.isna(a):
        return ""
    return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"


MEASURES = {
    "Ending AUM": ending_aum,
    "Ending AUM LY": ending_aum_ly,
    "AUM YoY %": lambda d, s: divide(ending_aum(d, s) - ending_aum_ly(d, s), ending_aum_ly(d, s)),
    "Net Flows": net_flows,
    "Market Change": market_change,
    "Organic Growth Rate": lambda d, s: divide(net_flows(d, s), ending_aum_ly(d, s)),
    "Ending Clients": ending_clients,
    "Avg AUM per Client": lambda d, s: divide(ending_aum(d, s), ending_clients(d, s)),
    "Fee Yield (bps)": fee_yield_bps,
    "AUM-Weighted Alpha": aum_weighted_alpha,
    "Alpha Signal": alpha_signal,
}

PAGE1_CARDS = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change", "Organic Growth Rate"]
SPLIT = ["Ending AUM", "Ending AUM LY", "Net Flows", "Market Change", "Organic Growth Rate"]
PAGE2_CARDS = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)", "AUM-Weighted Alpha",
               "Alpha Signal"]
TIERS = ["HNW", "Retail", "UHNW"]
REGIONS = ["Mid-Atlantic", "Midwest", "Northeast", "Southeast", "West"]


def jobs(d):
    """(slice, measures) in report order; a measure/slice pair appears once."""
    out = [(make_slice(d), PAGE1_CARDS)]
    out += [(make_slice(d, tier=t), SPLIT) for t in TIERS]
    out += [(make_slice(d, region=r), SPLIT) for r in REGIONS]
    detail = make_slice(d, tier=DETAIL_TIER)
    out.append((detail, [m for m in PAGE2_CARDS if m not in SPLIT]))  # Ending AUM already in SPLIT
    return out


# --------------------------------------------------------------- the Power BI query
def dax_query(d) -> str:
    """One DAX query returning (measure, slice, value) for every job, raw values as text."""
    lines = []
    for s, names in jobs(d):
        filters = [f"dim_date[year] = {YEAR}"]
        if s.tier:
            filters.append(f'dim_client[client_tier] = "{s.tier}"')
        if s.region:
            filters.append(f'dim_advisor[region] = "{s.region}"')
        for m in names:
            # & "" turns the raw number into text with full precision (no display formatting)
            lines.append(f'    ROW ( "measure", "{m}", "slice", "{s.label}", '
                         f'"value", CALCULATE ( [{m}], {", ".join(filters)} ) & "" )')
    return ("// HW7 Part D: every reconciled value, generated by scripts/01_reconcile_kpis.py --write-query\n"
            "// Run in DAX query view (or against the model) and save the grid as reports/powerbi_values.csv\n"
            "EVALUATE\nUNION (\n" + ",\n".join(lines) + "\n)\n")


# ------------------------------------------------------------------ power bi side
def read_powerbi() -> pd.DataFrame:
    if not PBI_FILE.exists():
        sys.exit(f"Missing {PBI_FILE.relative_to(HW_DIR)}: run the query in {QUERY_FILE.relative_to(HW_DIR)} first.")
    text = PBI_FILE.read_text(encoding="utf-8-sig")
    delim = "\t" if text.splitlines()[0].count("\t") >= 2 else ","  # DAX query view copies as TSV
    df = pd.read_csv(io.StringIO(text), sep=delim, dtype=str, keep_default_na=False, quoting=csv.QUOTE_MINIMAL)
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


def compare(row):
    m, pbi, pdv = row["measure"], row["powerbi_value"], row["pandas_value"]
    if pd.isna(pbi) and not isinstance(pbi, str):  # not exported from Power BI
        return pd.Series({"abs_diff": NAN, "match": False})
    if m in TEXT:
        return pd.Series({"abs_diff": NAN, "match": str(pbi).strip() == str(pdv).strip()})
    a, b = to_number(pbi), to_number(pdv)
    if math.isnan(a) and math.isnan(b):
        return pd.Series({"abs_diff": 0.0, "match": True})
    if math.isnan(a) or math.isnan(b):
        return pd.Series({"abs_diff": NAN, "match": False})
    diff = abs(a - b)
    tol = CURRENCY_TOL if m in CURRENCY | COUNT else RATIO_TOL
    return pd.Series({"abs_diff": diff, "match": diff <= tol})


def main():
    d = load()
    if "--write-query" in sys.argv:
        QUERY_FILE.write_text(dax_query(d), encoding="utf-8")
        n = sum(len(names) for _, names in jobs(d))
        print(f"{n} rows -> {QUERY_FILE.relative_to(HW_DIR)}")
        return

    pdv = pd.DataFrame([{"measure": m, "slice": s.label, "pandas_value": MEASURES[m](d, s)}
                        for s, names in jobs(d) for m in names])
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
    rec.to_csv(OUT_FILE, index=False)

    n, ok = len(rec), int(rec["match"].sum())
    print(f"{ok} of {n} rows match -> reports/{OUT_FILE.name}")
    bad = rec[~rec["match"]]
    if not bad.empty:
        print(bad.to_string(index=False))
        sys.exit(1)


if __name__ == "__main__":
    main()

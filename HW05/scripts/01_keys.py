"""HW5 Part A - prove every primary key is unique and every foreign key resolves.

Usage:  python scripts/01_keys.py      (run from the HW05/ folder)

Reads the eight clean CSVs in HW05/ and writes to reports/:
  pk_checks.csv   one row per table: rows, distinct, nulls, unique?
  fk_checks.csv   one row per foreign key: blanks, matched, orphans, match rate
  date_join.csv   for each fact date: share matching dim_date[date] vs dim_date[date_id]
Stops with an AssertionError if a primary key is not unique or a foreign key has orphans.
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent.parent
REPORTS_DIR = HERE / "reports"

TABLES = ["dim_advisor", "dim_benchmark", "dim_client", "dim_date", "dim_security",
          "fact_fees", "fact_portfolio_snapshot", "fact_transactions"]

PRIMARY_KEYS = {
    "dim_advisor": "advisor_id",
    "dim_benchmark": "benchmark_id",
    "dim_client": "client_id",
    "dim_date": "date_id",
    "dim_security": "security_id",
    "fact_fees": "fee_id",
    "fact_portfolio_snapshot": "snapshot_id",
    "fact_transactions": "txn_id",
}

# (table, fk column, dimension, dimension column, blanks allowed?)
FOREIGN_KEYS = [
    ("dim_client", "advisor_id", "dim_advisor", "advisor_id", False),
    ("dim_security", "benchmark_id", "dim_benchmark", "benchmark_id", False),
    ("fact_fees", "client_id", "dim_client", "client_id", False),
    ("fact_fees", "advisor_id", "dim_advisor", "advisor_id", False),
    ("fact_fees", "fee_date", "dim_date", "date", False),
    ("fact_portfolio_snapshot", "client_id", "dim_client", "client_id", False),
    ("fact_portfolio_snapshot", "advisor_id", "dim_advisor", "advisor_id", False),
    ("fact_portfolio_snapshot", "benchmark_id", "dim_benchmark", "benchmark_id", False),
    ("fact_portfolio_snapshot", "snapshot_date", "dim_date", "date", False),
    ("fact_transactions", "client_id", "dim_client", "client_id", False),
    ("fact_transactions", "advisor_id", "dim_advisor", "advisor_id", False),
    ("fact_transactions", "security_id", "dim_security", "security_id", True),   # blank on cash rows
    ("fact_transactions", "txn_date", "dim_date", "date", False),
]

FACT_DATES = [("fact_fees", "fee_date"), ("fact_portfolio_snapshot", "snapshot_date"),
              ("fact_transactions", "txn_date")]

CASH_TYPES = {"Deposit", "Withdrawal", "Advisory Fee"}


def find_csv(name):
    """Return the CSV for a table, accepting browser-download names such as 'dim_date (1).csv'."""
    hits = sorted(HERE.glob(f"{name}*.csv"))
    assert len(hits) == 1, f"expected one file for {name}, found {[h.name for h in hits]}"
    return hits[0]


def load_all():
    """Load every table as text so keys are compared exactly as stored."""
    return {t: pd.read_csv(find_csv(t), dtype=str, keep_default_na=False) for t in TABLES}


def check_primary_key(df, col):
    """Rows, distinct values and blanks of a primary key column."""
    key = df[col].str.strip()
    blanks = int(key.eq("").sum())
    return {"rows": len(df), "distinct": key.nunique(), "nulls": blanks,
            "unique": key.is_unique and blanks == 0}


def check_foreign_key(df, col, dim_df, dim_col):
    """Count blank, matched and orphan values of df[col] against dim_df[dim_col]."""
    fk = df[col].str.strip()
    pk = set(dim_df[dim_col].str.strip())
    blank = fk.eq("")
    orphan = ~blank & ~fk.isin(pk)
    present = int((~blank).sum())
    return {"rows": len(df), "blanks": int(blank.sum()), "matched": present - int(orphan.sum()),
            "orphans": int(orphan.sum()), "match_rate": (present - orphan.sum()) / present if present else 1.0,
            "orphan_values": sorted(fk[orphan].unique())[:10]}


def main():
    T = load_all()
    REPORTS_DIR.mkdir(exist_ok=True)

    pk_rows = [{"table": t, "primary_key": c, **check_primary_key(T[t], c)} for t, c in PRIMARY_KEYS.items()]
    pk = pd.DataFrame(pk_rows)
    pk.to_csv(REPORTS_DIR / "pk_checks.csv", index=False)
    print("Primary keys\n", pk.to_string(index=False), "\n")

    fk_rows = []
    for t, c, d, dc, blanks_ok in FOREIGN_KEYS:
        r = check_foreign_key(T[t], c, T[d], dc)
        fk_rows.append({"table": t, "foreign_key": c, "references": f"{d}[{dc}]", "blanks_allowed": blanks_ok, **r})
    fk = pd.DataFrame(fk_rows)
    fk.to_csv(REPORTS_DIR / "fk_checks.csv", index=False)
    print("Foreign keys\n", fk.drop(columns="orphan_values").to_string(index=False), "\n")

    # which dim_date column do the fact dates actually match?
    dd = T["dim_date"]
    date_rows = []
    for t, c in FACT_DATES:
        v = T[t][c].str.strip()
        date_rows.append({"table": t, "column": c, "example": v.iloc[0],
                          "match_dim_date_date": v.isin(set(dd["date"])).mean(),
                          "match_dim_date_date_id": v.isin(set(dd["date_id"])).mean()})
    dj = pd.DataFrame(date_rows)
    dj.to_csv(REPORTS_DIR / "date_join.csv", index=False)
    print("Fact dates vs dim_date\n", dj.to_string(index=False), "\n")

    # dim_client[client_since] is a date but not a join key: show why
    since = pd.to_datetime(T["dim_client"]["client_since"])
    print(f"dim_client[client_since]: {since.min().date()} to {since.max().date()}, "
          f"{(since < pd.Timestamp(dd['date'].min())).sum()} clients before dim_date starts ({dd['date'].min()})")

    # blank security_id must be exactly the cash rows
    x = T["fact_transactions"]
    blank_sec = x["security_id"].str.strip().eq("")
    is_cash = x["txn_type"].isin(CASH_TYPES)
    print(f"fact_transactions: {blank_sec.sum():,} blank security_id; "
          f"all cash rows = {(blank_sec == is_cash).all()}; by type: "
          f"{x.loc[blank_sec, 'txn_type'].value_counts().to_dict()}")

    # each fact's advisor_id should agree with the client's advisor in dim_client
    client_adv = T["dim_client"].set_index("client_id")["advisor_id"]
    for t in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
        agree = (T[t]["client_id"].map(client_adv) == T[t]["advisor_id"]).mean()
        print(f"{t}: advisor_id agrees with dim_client[advisor_id] on {agree:.2%} of rows")

    assert pk["unique"].all(), "a primary key is not unique or has blanks"
    assert (fk["orphans"] == 0).all(), "a foreign key has orphan values"
    assert (fk.loc[~fk["blanks_allowed"], "blanks"] == 0).all(), "a required foreign key has blanks"
    assert (blank_sec == is_cash).all(), "blank security_id does not line up with cash transaction types"
    print("\nAll 8 primary keys unique; all 13 foreign keys at 100% match.")


if __name__ == "__main__":
    main()

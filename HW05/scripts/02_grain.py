"""HW5 Part B - prove the grain of each fact table.

Usage:  python scripts/02_grain.py      (run from the HW05/ folder)

For each fact table, checks that the columns named in its grain sentence identify
exactly one row, alongside the alternative candidates I tested. Writes reports/grain_checks.csv.
Stops with an AssertionError if a declared grain is not unique.
"""
import importlib

import pandas as pd

keys = importlib.import_module("01_keys")

# (table, columns tested, is this the declared grain?)
GRAIN_TESTS = [
    ("fact_fees", ["client_id", "fee_date"], True),
    ("fact_fees", ["client_id", "fee_date", "fee_type"], False),
    ("fact_portfolio_snapshot", ["client_id", "snapshot_date"], True),
    ("fact_portfolio_snapshot", ["client_id", "year", "month"], False),
    ("fact_transactions", ["txn_id"], True),
    ("fact_transactions", ["client_id", "txn_date"], False),
    ("fact_transactions", ["client_id", "txn_date", "txn_type"], False),
    ("fact_transactions", ["client_id", "txn_date", "txn_type", "security_id"], False),
]


def check_grain(df, cols):
    """Rows, distinct combinations of cols, and rows that repeat an earlier combination."""
    dupes = int(df.duplicated(cols).sum())
    return {"rows": len(df), "distinct": len(df) - dupes, "duplicate_rows": dupes, "unique": dupes == 0}


def main():
    T = keys.load_all()
    keys.REPORTS_DIR.mkdir(exist_ok=True)

    g = pd.DataFrame([{"table": t, "columns": " + ".join(c), "declared_grain": d, **check_grain(T[t], c)}
                      for t, c, d in GRAIN_TESTS])
    g.to_csv(keys.REPORTS_DIR / "grain_checks.csv", index=False)
    print("Grain checks\n", g.to_string(index=False), "\n")

    f, s, x = T["fact_fees"], T["fact_portfolio_snapshot"], T["fact_transactions"]

    # monthly facts: every date is the 1st of the month
    for t, c in [("fact_fees", "fee_date"), ("fact_portfolio_snapshot", "snapshot_date")]:
        days = pd.to_datetime(T[t][c]).dt.day
        print(f"{t}[{c}]: all on day 1 = {(days == 1).all()}, {T[t][c].min()} to {T[t][c].max()}")

    # one account per client: account_type never changes and equals dim_client[primary_account_type]
    acct = s.groupby("client_id")["account_type"].nunique().max()
    primary = s["client_id"].map(T["dim_client"].set_index("client_id")["primary_account_type"])
    print(f"fact_portfolio_snapshot: max account types per client = {acct}, "
          f"account_type = dim_client[primary_account_type] on {(s['account_type'] == primary).mean():.2%}")

    # fee_type varies by month for a client, but only one fee is charged per client-month
    print(f"fact_fees: max fee types per client-month = "
          f"{f.groupby(['client_id', 'fee_date'])['fee_type'].nunique().max()}, "
          f"per client = {f.groupby('client_id')['fee_type'].nunique().max()}")
    no_fee = len(s) - s.merge(f, left_on=["client_id", "snapshot_date"], right_on=["client_id", "fee_date"]).shape[0]
    print(f"fact_fees vs snapshot: {no_fee:,} client-months have a snapshot but no fee row")

    # transactions: no business-key combination is unique; same-day repeats are separate events
    print(f"fact_transactions: rows identical apart from txn_id = {x.drop(columns='txn_id').duplicated().sum()}")

    assert g.loc[g["declared_grain"], "unique"].all(), "a declared grain is not unique"
    print("\nAll 3 declared grains unique.")


if __name__ == "__main__":
    main()

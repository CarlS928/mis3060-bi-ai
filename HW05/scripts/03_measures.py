"""HW5 Part C - show how each fact measure may (and may not) be added up.

Usage:  python scripts/03_measures.py      (run from the HW05/ folder)

For each numeric fact column, asks "if I add this across clients, across months,
and across both, what does the total represent?" and prints the evidence:
  - reconciliations that tie stored columns together (amount = AUM x bps, alpha = return - benchmark)
  - additive vs semi-additive: summing AUM across months against a true month-end total
  - non-additive: simple averages against AUM-weighted averages
Writes reports/measure_checks.csv. Stops with an AssertionError if a reconciliation fails.
"""
import importlib

import numpy as np
import pandas as pd

keys = importlib.import_module("01_keys")

NUMERIC = {
    "fact_fees": ["aum_basis", "bps_charged", "amount"],
    "fact_portfolio_snapshot": ["aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "cash_pct"],
    "fact_transactions": ["shares", "price", "amount"],
}


def load_numeric():
    """Load the facts with numeric types (01_keys loads text so keys compare exactly)."""
    return {t: pd.read_csv(keys.find_csv(t)) for t in NUMERIC}


def main():
    T = load_numeric()
    f, s, x = T["fact_fees"], T["fact_portfolio_snapshot"], T["fact_transactions"]
    checks = []

    def record(name, value, note=""):
        checks.append({"check": name, "value": value, "note": note})
        print(f"{name:<60} {value!s:>22}  {note}")

    print("Reconciliations")
    fee_ok = np.isclose(f.amount, f.aum_basis * f.bps_charged / 10_000 / 12, atol=0.02).mean()
    record("fees: amount = aum_basis x bps_charged / 10000 / 12", f"{fee_ok:.2%}")
    basis = f.merge(s, left_on=["client_id", "fee_date"], right_on=["client_id", "snapshot_date"])
    basis_ok = (basis.aum_basis == basis.aum).mean()
    record("fees: aum_basis = snapshot aum, same client-month", f"{basis_ok:.2%}")
    alpha_ok = np.isclose(s.active_alpha_ytd, s.return_ytd - s.benchmark_return_ytd, atol=2e-6).mean()
    record("snapshot: active_alpha_ytd = return_ytd - benchmark_return_ytd", f"{alpha_ok:.2%}")
    bench_const = s.groupby(["benchmark_id", "snapshot_date"]).benchmark_return_ytd.nunique().max()
    record("snapshot: distinct benchmark_return_ytd per benchmark-month", bench_const, "same value repeated per client")
    priced = x.txn_type.isin(["Buy", "Sell", "Dividend"])
    trade_ok = np.isclose(x.amount[priced], x.shares[priced] * x.price[priced], rtol=1e-3).mean()
    record("transactions: amount = shares x price (Buy/Sell/Dividend)", f"{trade_ok:.2%}")
    record("transactions: rows with amount <= 0", int((x.amount <= 0).sum()), "direction is in txn_type, not the sign")
    record("transactions: rows with shares <= 0", int((x.shares <= 0).sum()), "a Sell is positive shares too")

    print("\nAdditive vs semi-additive: AUM")
    last = s.snapshot_date.max()
    true_aum = s.loc[s.snapshot_date == last, "aum"].sum()
    summed_aum = s.aum.sum()
    record(f"snapshot: firm AUM on {last} (sum across clients)", f"${true_aum:,.0f}", "correct: one month")
    record("snapshot: SUM(aum) across all 60 months", f"${summed_aum:,.0f}",
           f"{summed_aum / true_aum:.0f}x the real AUM: meaningless")
    yr = s[s.year == 2024]
    avg_aum = yr.groupby("snapshot_date").aum.sum().mean()
    record("snapshot: 2024 average monthly firm AUM", f"${avg_aum:,.0f}", "average over months, sum over clients")
    record("fees: SUM(aum_basis) in 2024", f"${f.loc[f.fee_date.str[:4] == '2024', 'aum_basis'].sum():,.0f}",
           "same trap: a balance summed over months")

    print("\nAdditive: fee and transaction amounts")
    by_month = f.groupby("fee_date").amount.sum().sum()
    by_client = f.groupby("client_id").amount.sum().sum()
    record("fees: SUM(amount) via months = via clients = total", f"${f.amount.sum():,.2f}",
           f"months {by_month:,.2f} / clients {by_client:,.2f}")
    flows = x.groupby("txn_type").amount.sum()
    record("transactions: net new money = Deposit - Withdrawal", f"${flows['Deposit'] - flows['Withdrawal']:,.0f}")
    record("transactions: SUM(amount) over all types", f"${x.amount.sum():,.0f}",
           "mixes inflows, outflows, trades and fees: meaningless")

    print("\nNon-additive: rates, returns, percentages")
    simple_bps = f.bps_charged.mean()
    eff_bps = f.amount.sum() * 12 * 10_000 / f.aum_basis.sum()
    record("fees: simple AVERAGE(bps_charged)", f"{simple_bps:.2f}")
    record("fees: effective bps = SUM(amount) x 12 x 10000 / SUM(aum_basis)", f"{eff_bps:.2f}", "AUM-weighted")
    dec = s[s.snapshot_date == last]
    record(f"snapshot: simple AVERAGE(return_ytd), {last}", f"{dec.return_ytd.mean():.2%}")
    record(f"snapshot: AUM-weighted return_ytd, {last}", f"{np.average(dec.return_ytd, weights=dec.aum):.2%}")
    record(f"snapshot: SUM(return_ytd), {last}", f"{dec.return_ytd.sum():,.0%}", "meaningless")
    c1 = s[(s.client_id == 1) & (s.year == 2024)].sort_values("snapshot_date")
    record("snapshot: client 1, 2024: SUM of 12 monthly return_ytd", f"{c1.return_ytd.sum():.2%}",
           f"vs latest YTD value {c1.return_ytd.iloc[-1]:.2%}")
    record(f"snapshot: simple AVERAGE(cash_pct), {last}", f"{dec.cash_pct.mean():.2%}")
    record(f"snapshot: AUM-weighted cash_pct, {last}", f"{np.average(dec.cash_pct, weights=dec.aum):.2%}")
    record("transactions: simple AVERAGE(price), Buy rows", f"${x.price[x.txn_type == 'Buy'].mean():.2f}")
    buys = x[x.txn_type == "Buy"]
    record("transactions: share-weighted price, Buy rows", f"${buys.amount.sum() / buys.shares.sum():.2f}")

    pd.DataFrame(checks).to_csv(keys.REPORTS_DIR / "measure_checks.csv", index=False)

    assert fee_ok == 1 and basis_ok == 1 and alpha_ok == 1 and trade_ok == 1, "a reconciliation failed"
    assert bench_const == 1, "benchmark return differs between clients on the same benchmark and month"
    print("\nAll reconciliations hold.")


if __name__ == "__main__":
    main()

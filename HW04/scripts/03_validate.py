"""HW4 Part D - referential integrity, rule checks, reconciliations, outliers, scorecard.

Usage:  python scripts/03_validate.py

Runs every check on BOTH data/raw and data/clean and writes to reports/:
  ri_results.csv, rule_checks.csv, reconciliations.csv, outliers_iqr.csv,
  data_quality_scorecard.csv  (one row per table per stage)
"""
import numpy as np
import pandas as pd

from dq_config import (CLEAN_DIR, COLUMNS, NATURAL_KEYS, PRIMARY_KEYS, RAW_DIR, RELATIONSHIPS, REPORTS_DIR, TABLES,
                       is_blank, load_all, parses_as, to_num)


def check_referential_integrity(fact_df, fact_key, dim_df, dim_key):
    """Check that every value of fact_df[fact_key] exists in dim_df[dim_key].

    Keys are compared exactly as stored (after trimming whitespace), the way a
    text join or a BI relationship would see them. Blank keys are counted
    separately and are not treated as orphans.

    Returns a dict:
      rows, null_keys, null_key_rate  - blank foreign keys
      matched, match_rate             - share of NON-blank keys found in the dimension
      orphan_count, orphan_rows       - count and the fact rows whose key is missing
      distinct_orphan_keys            - sorted list of the missing key values
    """
    fk = fact_df[fact_key].astype(str).str.strip()
    pk = set(dim_df[dim_key].astype(str).str.strip())
    null = fk.eq("") | fact_df[fact_key].isna()
    present = ~null
    found = fk.isin(pk) & present
    orphan = present & ~found
    n_present = int(present.sum())
    return {
        "rows": len(fact_df),
        "null_keys": int(null.sum()),
        "null_key_rate": null.mean() if len(fact_df) else 0.0,
        "matched": int(found.sum()),
        "match_rate": found.sum() / n_present if n_present else 1.0,
        "orphan_count": int(orphan.sum()),
        "orphan_rows": fact_df[orphan],
        "distinct_orphan_keys": sorted(fk[orphan].unique(), key=lambda v: (len(v), v)),
    }


# rule failures still expected after cleaning, each with a decision-log entry
KNOWN_LIMITATIONS = [("dim_client", "risk_profile")]   # D03: 75 profiles not on file; filled 'Unknown', not guessed


# --- rule-based checks ------------------------------------------------------
def row_rules(T):
    """Business rules beyond column ranges: (table, column, rule, checked_mask, pass_mask)."""
    out = []
    x = T["fact_transactions"]
    sh, pr, am = to_num(x.shares), to_num(x.price), to_num(x.amount)
    trade = x.txn_type.isin(["Buy", "Sell", "Dividend"])
    cash = x.txn_type.isin(["Deposit", "Withdrawal", "Advisory Fee"])
    out.append(("fact_transactions", "shares", "sign: shares > 0 on every Buy/Sell/Dividend", trade, sh > 0))
    out.append(("fact_transactions", "amount", "sign: amount > 0 on every row", x.txn_id.notna(), am > 0))
    out.append(("fact_transactions", "security_id/shares/price", "blank exactly on cash-flow types",
                x.txn_id.notna(), cash == (is_blank(x.security_id) & is_blank(x.shares) & is_blank(x.price))))
    out.append(("fact_transactions", "amount", "amount = shares * price (+-0.01)", trade, (sh * pr - am).abs() <= 0.01))
    f = T["fact_fees"]
    out.append(("fact_fees", "amount", "amount = aum_basis*bps/10000/12 (+-0.01)", f.fee_id.notna(),
                ((to_num(f.aum_basis) * to_num(f.bps_charged) / 120000).round(2) - to_num(f.amount)).abs() <= 0.011))
    out.append(("fact_fees", "fee_date", "fee_date is 1st of month", f.fee_id.notna(), f.fee_date.str[8:] == "01"))
    p = T["fact_portfolio_snapshot"]
    sd = pd.to_datetime(p.snapshot_date, errors="coerce")
    out.append(("fact_portfolio_snapshot", "year/month", "year/month agree with snapshot_date", p.snapshot_id.notna(),
                (to_num(p.year) == sd.dt.year) & (to_num(p.month) == sd.dt.month)))
    out.append(("fact_portfolio_snapshot", "active_alpha_ytd", "alpha = return - benchmark (+-0.00005)",
                p.snapshot_id.notna(),
                (to_num(p.return_ytd) - to_num(p.benchmark_return_ytd) - to_num(p.active_alpha_ytd)).abs() <= 0.0000501))
    s = T["dim_security"]
    etf = s.is_etf == "True"
    out.append(("dim_security", "sector/expense_ratio_bps", "ETF: no sector + has expense ratio; stock: reverse",
                s.security_id.notna(), np.where(etf, is_blank(s.sector) & ~is_blank(s.expense_ratio_bps),
                                                ~is_blank(s.sector) & is_blank(s.expense_ratio_bps))))
    c = T["dim_client"]
    band = pd.cut(to_num(c.initial_aum), [0, 500_000, 5_000_000, np.inf], labels=["Retail", "HNW", "UHNW"],
                  right=False).astype(str)
    out.append(("dim_client", "client_tier", "tier agrees with initial_aum band", c.client_id.notna(),
                band == c.client_tier))
    d = T["dim_date"]
    dt = pd.to_datetime(d.date, errors="coerce")
    out.append(("dim_date", "derived columns", "year/quarter/month/day names agree with date", d.date_id.notna(),
                (to_num(d.year) == dt.dt.year) & (to_num(d.quarter) == dt.dt.quarter) & (to_num(d.month) == dt.dt.month)
                & (d.month_name == dt.dt.month_name()) & (d.day_of_week == dt.dt.day_name())))
    return out


def rule_checks(T, stage):
    rows = []
    for t, spec in COLUMNS.items():
        df = T[t]
        for col, cs in spec.items():
            vals = df[col][~is_blank(df[col])]
            if "missing_tokens" in cs:
                on_file = ~is_blank(df[col]) & ~df[col].isin(cs["missing_tokens"])
                rows.append((t, col, "value on file (not blank / not a missing code)", len(df), int(on_file.sum())))
            if "allowed" in cs:
                rows.append((t, col, "allowed values", len(vals), int(vals.isin(cs["allowed"]).sum())))
            if "pattern" in cs:
                rows.append((t, col, f"pattern {cs['pattern']}", len(vals), int(vals.str.fullmatch(cs["pattern"]).sum())))
            if "min" in cs or "max" in cs:
                if cs["type"] == "date":
                    ok = parses_as(vals, "date") & (vals >= cs.get("min", "0000")) & (vals <= cs.get("max", "9999"))
                else:
                    num = to_num(vals)
                    ok = num.notna()
                    if "min" in cs:
                        ok &= num >= cs["min"]
                    if "max" in cs:
                        ok &= num <= cs["max"]
                rng = f"range [{cs.get('min', '-inf')}, {cs.get('max', 'inf')}]"
                rows.append((t, col, rng, len(vals), int(ok.sum())))
    for t, col, rule, checked, passed in row_rules(T):
        checked = pd.Series(checked).fillna(False).astype(bool).values
        passed = pd.Series(passed).fillna(False).astype(bool).values
        rows.append((t, col, rule, int(checked.sum()), int((checked & passed).sum())))
    out = pd.DataFrame(rows, columns=["table", "column", "rule", "rows_checked", "rows_passed"])
    out["failures"] = out.rows_checked - out.rows_passed
    out["pass_rate"] = (out.rows_passed / out.rows_checked.replace(0, np.nan)).round(6)
    out.insert(0, "stage", stage)
    return out


# --- cross-table reconciliations ---------------------------------------------
def reconciliations(T, stage):
    f, p, c, x = T["fact_fees"], T["fact_portfolio_snapshot"], T["dim_client"], T["fact_transactions"]
    rows = []
    # 1. fee basis recomputed from the snapshot table
    j = f.merge(p[["client_id", "snapshot_date", "aum"]], left_on=["client_id", "fee_date"],
                right_on=["client_id", "snapshot_date"], how="left")
    ok = (to_num(j.aum_basis) - to_num(j.aum)).abs() <= 0.005
    rows.append(("fact_fees.aum_basis vs fact_portfolio_snapshot.aum (same client-month)", len(j), int(ok.sum()),
                 f"stored sum {to_num(j.aum_basis).sum():,.2f} vs snapshot sum {to_num(j.aum).sum():,.2f}"))
    # 2. fee amount recomputed from snapshot AUM x bps, vs stored amount
    recomputed = (to_num(j.aum) * to_num(j.bps_charged) / 120000).round(2)
    ok = (recomputed - to_num(j.amount)).abs() <= 0.011
    rows.append(("fact_fees.amount vs snapshot aum * bps_charged / 10000 / 12", len(j), int(ok.sum()),
                 f"recomputed total {recomputed.sum():,.2f} vs stored {to_num(j.amount).sum():,.2f}"))
    # 3. trade amount recomputed from shares x price
    tr = x[~is_blank(x.shares)]
    rec = to_num(tr.shares) * to_num(tr.price)
    ok = (rec - to_num(tr.amount)).abs() <= 0.01
    rows.append(("fact_transactions.amount vs shares * price (Buy/Sell/Dividend)", len(tr), int(ok.sum()),
                 f"recomputed total {rec.sum():,.2f} vs stored {to_num(tr.amount).sum():,.2f}"))
    # 4. advisor on each fact = advisor on the client
    for t in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
        m = T[t][["client_id", "advisor_id"]].merge(c[["client_id", "advisor_id"]], on="client_id", how="left",
                                                    suffixes=("", "_c"))
        ok = m.advisor_id == m.advisor_id_c
        rows.append((f"{t}.advisor_id vs dim_client.advisor_id", len(m), int(ok.sum()),
                     f"{m.advisor_id_c.isna().sum()} rows have no client to compare"))
    # 5. snapshot account type = client primary account type
    m = p[["client_id", "account_type"]].merge(c[["client_id", "primary_account_type"]], on="client_id", how="left")
    rows.append(("fact_portfolio_snapshot.account_type vs dim_client.primary_account_type", len(m),
                 int((m.account_type == m.primary_account_type).sum()), ""))
    # 6. alpha recomputed from return and benchmark (same table, two stored measures)
    resid = (to_num(p.return_ytd) - to_num(p.benchmark_return_ytd) - to_num(p.active_alpha_ytd)).abs()
    rows.append(("fact_portfolio_snapshot.active_alpha_ytd vs return_ytd - benchmark_return_ytd", len(p),
                 int((resid <= 0.0000501).sum()), f"{resid.isna().sum()} rows unparseable"))
    out = pd.DataFrame(rows, columns=["reconciliation", "rows_compared", "rows_agree", "note"])
    out["agree_rate"] = (out.rows_agree / out.rows_compared).round(6)
    out.insert(0, "stage", stage)
    return out


# --- IQR outliers ---------------------------------------------------------
IQR_COLUMNS = [("fact_portfolio_snapshot", "return_ytd"), ("fact_portfolio_snapshot", "active_alpha_ytd"),
               ("fact_portfolio_snapshot", "aum"), ("fact_transactions", "amount"), ("dim_client", "initial_aum")]


def iqr_outliers(T, stage):
    rows = []
    for t, col in IQR_COLUMNS:
        v = to_num(T[t][col]).dropna()
        q1, q3 = v.quantile([0.25, 0.75])
        lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
        rows.append((stage, t, col, len(v), q1, q3, lo, hi, int((v < lo).sum()), int((v > hi).sum()),
                     round(100 * ((v < lo) | (v > hi)).mean(), 3)))
    return pd.DataFrame(rows, columns=["stage", "table", "column", "values", "q1", "q3", "lower_fence", "upper_fence",
                                       "below", "above", "pct_flagged"])


# --- scorecard ---------------------------------------------------------------
def scorecard(T, stage, ri, rules):
    rows = []
    for t in TABLES:
        df, spec = T[t], dict(COLUMNS[t])
        spec.update({c: {"type": "bool01"} for c in df.columns if c.startswith("flag_")})
        required = [c for c in df.columns if not spec.get(c, {}).get("nullable")]
        missing = sum((is_blank(df[c]) | df[c].isin(spec.get(c, {}).get("missing_tokens", []))).sum()
                      for c in required)
        completeness = 1 - missing / (len(df) * len(required))
        pk = PRIMARY_KEYS[t]
        dup = df[pk].duplicated(keep=False)
        if t in NATURAL_KEYS:
            dup |= df.duplicated(subset=NATURAL_KEYS[t], keep=False)
        uniqueness = 1 - dup.mean()
        typed = [c for c in df.columns if spec.get(c, {}).get("type", "text") != "text"]
        n_vals = sum((~is_blank(df[c])).sum() for c in typed)
        n_ok = sum(parses_as(df[c][~is_blank(df[c])], spec[c]["type"]).sum() for c in typed)
        r = rules[rules.table == t]
        rel = ri[ri.from_table == t]
        rows.append({
            "table": t, "stage": stage, "rows": len(df),
            "pct_completeness": round(100 * completeness, 3),
            "pct_key_uniqueness": round(100 * uniqueness, 3),
            "pct_type_validity": round(100 * n_ok / n_vals, 3) if n_vals else 100.0,
            "pct_rule_pass": round(100 * r.rows_passed.sum() / r.rows_checked.sum(), 3) if r.rows_checked.sum()
            else "n/a (no bounded columns)",
            "pct_referential_match": round(100 * rel.matched.sum() / (rel.rows - rel.null_keys).sum(), 3)
            if len(rel) else "n/a (no foreign keys)",
        })
    return pd.DataFrame(rows)


def run(stage, data_dir):
    T = load_all(data_dir)
    ri_rows = []
    for ft, fc, dt, dc in RELATIONSHIPS:
        r = check_referential_integrity(T[ft], fc, T[dt], dc)
        ri_rows.append({"stage": stage, "from_table": ft, "from_column": fc, "to_table": dt, "to_column": dc,
                        "rows": r["rows"], "null_keys": r["null_keys"], "null_key_rate": round(r["null_key_rate"], 6),
                        "matched": r["matched"], "match_rate": round(r["match_rate"], 6),
                        "orphan_rows": r["orphan_count"], "distinct_orphan_keys": len(r["distinct_orphan_keys"]),
                        "orphan_key_examples": ", ".join(r["distinct_orphan_keys"][:5])})
    ri = pd.DataFrame(ri_rows)
    rules = rule_checks(T, stage)
    rec = reconciliations(T, stage)
    out = iqr_outliers(T, stage)
    sc = scorecard(T, stage, ri, rules)
    return ri, rules, rec, out, sc


def main():
    results = [run("raw", RAW_DIR), run("clean", CLEAN_DIR)]
    names = ["ri_results", "rule_checks", "reconciliations", "outliers_iqr", "data_quality_scorecard"]
    frames = {n: pd.concat([r[i] for r in results], ignore_index=True) for i, n in enumerate(names)}
    frames["data_quality_scorecard"] = frames["data_quality_scorecard"].sort_values(
        ["table", "stage"], key=lambda s: s.map({"raw": 0, "clean": 1}) if s.name == "stage" else s)
    for n, df in frames.items():
        df.to_csv(REPORTS_DIR / f"{n}.csv", index=False, lineterminator="\n")

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 20)
    ri = frames["ri_results"]
    print("=== Referential integrity (13 relationships)")
    print(ri.pivot_table(index=["from_table", "from_column", "to_table"], columns="stage",
                         values=["match_rate", "orphan_rows"], sort=False).to_string())
    print("\n=== Rule checks with failures")
    rules = frames["rule_checks"]
    piv = rules.pivot_table(index=["table", "column", "rule"], columns="stage", values="failures", sort=False)
    print(piv[(piv.fillna(0) > 0).any(axis=1)].to_string())
    print(f"\n{len(rules) // 2} rules per stage; failures raw={rules[rules.stage == 'raw'].failures.sum():,} "
          f"clean={rules[rules.stage == 'clean'].failures.sum():,}")
    print("\n=== Cross-table reconciliations")
    print(frames["reconciliations"][["stage", "reconciliation", "rows_compared", "rows_agree", "agree_rate"]].to_string(index=False))
    print("\n=== IQR outliers")
    print(frames["outliers_iqr"].to_string(index=False))
    print("\nFlagged is not the same as wrong: these columns have no natural bound and are right-skewed "
          "(small accounts, large clients), so the IQR fence marks rare-but-valid values. Every flagged return "
          "still satisfies the alpha identity; an outlier is a prompt to investigate, not a reason to change or delete.")
    print("\n=== Data quality scorecard")
    print(frames["data_quality_scorecard"].to_string(index=False))

    # the clean stage must pass what the cleaning promised
    clean_ri = ri[ri.stage == "clean"]
    assert (clean_ri.match_rate == 1.0).all(), "clean data still has orphans"
    clean_fail = rules[(rules.stage == "clean") & (rules.failures > 0)]
    unexpected = clean_fail[~clean_fail.set_index(["table", "column"]).index.isin(KNOWN_LIMITATIONS)]
    assert unexpected.empty, f"clean data fails rules not documented as limitations:\n{unexpected}"
    print(f"\nclean-stage rule failures are all documented limitations: {clean_fail[['table', 'column', 'failures']].values.tolist()}")


if __name__ == "__main__":
    main()

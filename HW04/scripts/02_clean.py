"""HW4 Part C - clean the eight Wildcat Capital tables.

Usage:  python scripts/02_clean.py

Reads data/raw/*.csv as text, applies one transformation at a time (each one
printed, checked before/after and asserted), and writes:
  data/clean/<same 8 file names>.csv
  data/audit/cleaning_log.csv, value_changes.csv, quarantine_*.csv
Raw files are never modified. Decision ids (D01...) refer to decision_log.md.
"""
from decimal import Decimal

import pandas as pd

from dq_config import (AUDIT_DIR, CLEAN_DIR, COLUMNS, NATURAL_KEYS, PRIMARY_KEYS, TABLES, is_blank, load_all,
                       parses_as, to_num)

STATE_MAP = {"Pennsylvania": "PA", "Florida": "FL", "New York": "NY", "New Jersey": "NJ",
             "California": "CA", "Illinois": "IL", "Texas": "TX"}

LOG, CHANGES, QUARANTINE = [], [], {}


def log(table, decision, issue, action, rows, note=""):
    LOG.append({"table": table, "decision_id": decision, "issue": issue, "action": action,
                "rows_affected": int(rows), "note": note})


def record_changes(table, df, mask, column, new_values):
    """Log old -> new for every changed cell, then apply the change."""
    key = PRIMARY_KEYS[table]
    old = df.loc[mask, column]
    new = pd.Series(new_values, index=df.index)[mask] if not isinstance(new_values, pd.Series) else new_values[mask]
    changed = old != new
    CHANGES.append(pd.DataFrame({"table": table, "key_column": key, "key": df.loc[mask, key][changed],
                                 "column": column, "old_value": old[changed], "new_value": new[changed]}))
    df.loc[mask, column] = new
    return int(changed.sum())


def quarantine(name, table, df, mask, reason, decision, extra=None):
    q = df[mask].copy()
    if extra is not None:
        q = q.assign(**extra)
    q["quarantine_reason"] = reason
    q["decision_id"] = decision
    QUARANTINE.setdefault(table, []).append((name, q))
    return df[~mask].copy()


def step(title):
    print(f"\n=== {title}")


def show(label, before, after):
    print(f"    {label:<48} before={before!s:<14} after={after!s}")


# --- dimension tables --------------------------------------------------------
def dedupe_clients(T):
    step("D01 dim_client: quarantine near-duplicate clients")
    c = T["dim_client"]
    nk = NATURAL_KEYS["dim_client"]
    g = c.merge(c, on=nk, suffixes=("", "_dup"))
    g = g[to_num(g.client_id) < to_num(g.client_id_dup)]
    dup_ids = set(g.client_id_dup)

    # verify before acting: every non-name column identical, names differ by one trailing char,
    # and no fact row references the copy
    for col in [x for x in c.columns if x not in nk + ["client_id", "last_name"]]:
        assert (g[col] == g[f"{col}_dup"]).all(), f"pair differs on {col}"
    for a, b in zip(g.last_name, g.last_name_dup):
        s, l = sorted([a, b], key=len)
        assert len(l) - len(s) == 1 and l.startswith(s), f"{a}/{b} is not a one-character edit"
    for ft in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
        refs = T[ft].client_id.isin(dup_ids).sum()
        assert refs == 0, f"{ft} references a duplicate client ({refs} rows)"
    print(f"    {len(g)} pairs verified: identical except last_name; 0 fact rows reference the copies")

    before = len(c)
    mask = c.client_id.isin(dup_ids)
    T["dim_client"] = quarantine("dim_client_duplicates", "dim_client", c, mask,
                                 "near-duplicate of duplicate_of (one-character last_name edit)", "D01",
                                 extra={"duplicate_of": c.client_id[mask].map(dict(zip(g.client_id_dup, g.client_id)))})
    c = T["dim_client"]
    show("rows", before, len(c))
    show("natural-key duplicates", int(mask.sum()), int(c.duplicated(subset=nk).sum()))
    assert len(c) == before - len(dup_ids) and not c.duplicated(subset=nk).any()
    log("dim_client", "D01", "near-duplicate clients (ids 2501-2525)", "quarantine", mask.sum(),
        "pairs identical on all non-name columns; copies had 0 fact rows")


def standardize_state(T):
    step("D02 dim_client.state: full state names -> USPS codes")
    c = T["dim_client"]
    mask = c.state.isin(STATE_MAP)
    pa_before = int(c.state.isin(["PA", "Pennsylvania"]).sum())
    n = record_changes("dim_client", c, mask, "state", c.state.map(STATE_MAP))
    allowed = COLUMNS["dim_client"]["state"]["allowed"]
    show("rows not a 2-letter code", int(mask.sum()), int((~c.state.isin(allowed)).sum()))
    show("PA (PA + Pennsylvania) count", pa_before, int((c.state == "PA").sum()))
    assert c.state.isin(allowed).all() and (c.state == "PA").sum() == pa_before
    log("dim_client", "D02", "state written as full name", "standardize", n, str(STATE_MAP))


def fill_risk_profile(T):
    step("D03 dim_client.risk_profile: blank -> 'Unknown' (not inferred)")
    c = T["dim_client"]
    before_counts = c.risk_profile.value_counts()
    mask = is_blank(c.risk_profile)
    n = record_changes("dim_client", c, mask, "risk_profile", "Unknown")
    after_counts = c.risk_profile.value_counts()
    show("blank risk_profile", int(mask.sum()), int(is_blank(c.risk_profile).sum()))
    assert not is_blank(c.risk_profile).any() and after_counts["Unknown"] == mask.sum()
    assert (after_counts.drop("Unknown") == before_counts.drop("")).all(), "a real category changed"
    log("dim_client", "D03", "blank risk_profile", "fill", n,
        "literal 'Unknown'; snapshots use benchmark 3 but that is not proof of 'Balanced'")


# --- fact tables -------------------------------------------------------------
def convert_security_id(T):
    step("D10 fact_transactions.security_id: '45.0' -> '45'")
    x, sec = T["fact_transactions"], T["dim_security"]
    mask = ~is_blank(x.security_id)
    assert x.security_id[mask].str.fullmatch(r"\d+\.0").all(), "a security_id has a real fraction"
    match_before = x.security_id[mask].isin(sec.security_id).mean()
    n = record_changes("fact_transactions", x, mask, "security_id", x.security_id.str.replace(r"\.0$", "", regex=True))
    match_after = x.security_id[mask].isin(sec.security_id).mean()
    show("text-exact match to dim_security", f"{match_before:.1%}", f"{match_after:.1%}")
    assert match_after == 1.0 and parses_as(x.security_id[mask], "int").all()
    log("fact_transactions", "D10", "security_id stored as float text", "convert", n,
        "numeric value unchanged; match to dim_security 0% -> 100%")


def quarantine_orphan_clients(T):
    step("D13 fact_transactions: quarantine rows whose client_id is not in dim_client")
    x, c = T["fact_transactions"], T["dim_client"]
    mask = ~x.client_id.isin(c.client_id)
    for ft in ["fact_fees", "fact_portfolio_snapshot"]:
        assert not T[ft].client_id.isin(x.client_id[mask]).any(), f"orphan id appears in {ft}; could remap"
    before = len(x)
    amt = to_num(x.amount[mask]).sum()
    n_ids = x.client_id[mask].nunique()
    x_orph = x[mask]
    T["fact_transactions"] = quarantine("fact_transactions_orphans", "fact_transactions", x, mask,
                                        "client_id not in dim_client, fact_fees or fact_portfolio_snapshot", "D13")
    x = T["fact_transactions"]
    show("rows", before, len(x))
    show("client_id match rate", f"{1 - mask.mean():.4%}", f"{x.client_id.isin(c.client_id).mean():.4%}")
    assert x.client_id.isin(c.client_id).all() and len(x) == before - mask.sum()
    log("fact_transactions", "D13", "orphan client_id", "quarantine", mask.sum(),
        f"{n_ids} distinct ids; amount ${amt:,.2f}; {(~is_blank(x_orph.security_id)).sum()} had security_id "
        "converted by D10 (quarantine file keeps raw values)")


def fix_negative_shares(T):
    step("D12 fact_transactions.shares: negative Buys -> absolute value")
    x = T["fact_transactions"]
    sh, pr, am = to_num(x.shares), to_num(x.price), to_num(x.amount)
    mask = (sh < 0).fillna(False)
    assert (x.txn_type[mask] == "Buy").all()
    recon = ((sh[mask].abs() * pr[mask] - am[mask]).abs() <= 0.01)
    show("negatives reconciling as |shares|*price=amount", f"{recon.sum()}/{mask.sum()}", "")
    assert recon.all(), "a negative row does not reconcile; magnitude may be wrong too"
    n = record_changes("fact_transactions", x, mask, "shares", x.shares.str.lstrip("-"))
    sh = to_num(x.shares)
    trades = sh.notna()
    resid = (sh[trades] * pr[trades] - am[trades]).abs()
    show("negative shares", int(mask.sum()), int((sh < 0).sum()))
    show("trades with |shares*price - amount| > 0.01", int(mask.sum()), int((resid > 0.01).sum()))
    assert (sh < 0).sum() == 0 and (resid <= 0.01).all()
    log("fact_transactions", "D12", "negative shares on Buy", "convert", n,
        "sign only; all reconcile to amount within $0.01")


def convert_percent_returns(T):
    step("D17 fact_portfolio_snapshot.return_ytd: '9.28%' -> 0.0928")
    p = T["fact_portfolio_snapshot"]
    mask = parses_as(p.return_ytd, "percent")
    new = p.return_ytd.where(~mask, p.return_ytd[mask].map(lambda v: format(Decimal(v.rstrip("%")) / 100, "f")))
    n = record_changes("fact_portfolio_snapshot", p, mask, "return_ytd", new)
    resid = (to_num(p.return_ytd) - to_num(p.benchmark_return_ytd) - to_num(p.active_alpha_ytd)).abs()
    show("percent strings", int(mask.sum()), int(parses_as(p.return_ytd, "percent").sum()))
    show("max |return - benchmark - alpha| on converted", "n/a (unparseable)", f"{resid[mask].max():.6f}")
    assert not parses_as(p.return_ytd, "percent").any() and resid[mask].max() <= 0.0000501
    log("fact_portfolio_snapshot", "D17", "return_ytd as percent string", "convert", n,
        "value/100; alpha identity holds within 0.00005 (2-dp source rounding)")


def standardize_sci_notation(T):
    p = T["fact_portfolio_snapshot"]
    for col in ["return_ytd", "active_alpha_ytd"]:
        step(f"D18 fact_portfolio_snapshot.{col}: scientific notation -> plain decimal")
        mask = p[col].str.contains(r"[eE]", regex=True)
        old_num = to_num(p[col][mask])
        new = p[col].where(~mask, p[col][mask].map(lambda v: format(Decimal(v), "f")))
        n = record_changes("fact_portfolio_snapshot", p, mask, col, new)
        show("values in scientific notation", int(mask.sum()), int(p[col].str.contains(r"[eE]").sum()))
        assert not p[col].str.contains(r"[eE]").any() and (to_num(p[col][mask]) == old_num).all()
        log("fact_portfolio_snapshot", "D18", f"{col} in scientific notation", "standardize", n,
            "numeric value identical")


# --- flags (added last, on final rows) --------------------------------------
def add_flag(table, df, name, mask, decision, issue, note):
    df[name] = mask.astype(int).astype(str).values
    print(f"    {table}.{name}: {int(mask.sum()):,} rows = 1")
    assert df[name].isin(["0", "1"]).all() and (df[name] == "1").sum() == mask.sum()
    log(table, decision, issue, "flag", mask.sum(), note)


def add_flags(T):
    x, p, f, d, c = (T["fact_transactions"], T["fact_portfolio_snapshot"], T["fact_fees"], T["dim_date"],
                     T["dim_client"])
    step("D14 flag_non_trading_day on Buy/Sell")
    td = x.txn_date.map(dict(zip(d.date, d.is_trading_day)))
    assert td.notna().all()
    add_flag("fact_transactions", x, "flag_non_trading_day", x.txn_type.isin(["Buy", "Sell"]) & (td == "0"),
             "D14", "Buy/Sell on non-trading day", "date kept; true trade date unknown")

    step("D15 flag_after_last_snapshot for inactive clients")
    last = p.groupby("client_id").snapshot_date.max()
    inactive = set(c.client_id[c.is_active == "False"])
    after = x.client_id.isin(inactive) & ((x.txn_date.str[:7] + "-01") > x.client_id.map(last))
    add_flag("fact_transactions", x, "flag_after_last_snapshot", after, "D15",
             "transaction after inactive client's last snapshot", "account closed or snapshot feed stopped early")

    step("D19 flag_aum_floor where AUM is exactly 1000.0")
    add_flag("fact_portfolio_snapshot", p, "flag_aum_floor", to_num(p.aum) == 1000, "D19",
             "aum at 1000.0 floor", "value consistent with returns and fees; true balance unknown")
    add_flag("fact_fees", f, "flag_aum_floor", to_num(f.aum_basis) == 1000, "D19",
             "aum_basis at 1000.0 floor", "fee = 1000*bps/120000 reconciles; left unchanged")


# --- reconciliations on the clean data --------------------------------------
def reconcile(T):
    step("Reconciliation: fee amount recomputed vs stored, fee basis vs snapshot AUM")
    f, p = T["fact_fees"], T["fact_portfolio_snapshot"]
    calc = (to_num(f.aum_basis) * to_num(f.bps_charged) / 10000 / 12).round(2)
    bad = ((calc - to_num(f.amount)).abs() > 0.011).sum()
    j = f.merge(p[["client_id", "snapshot_date", "aum"]], left_on=["client_id", "fee_date"],
                right_on=["client_id", "snapshot_date"], how="left", validate="one_to_one")
    basis_bad = ((to_num(j.aum_basis) - to_num(j.aum)).abs() > 0.005).sum() + j.aum.isna().sum()
    show("fees where amount != aum*bps/10000/12", "", bad)
    show("fees where aum_basis != snapshot aum", "", basis_bad)
    assert bad == 0 and basis_bad == 0
    for t in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
        m = T[t].merge(T["dim_client"][["client_id", "advisor_id"]], on="client_id", suffixes=("", "_c"))
        assert (m.advisor_id == m.advisor_id_c).all() and len(m) == len(T[t])
    print("    advisor_id agrees with dim_client in all 3 fact tables")


def log_left_as_is():
    for t, d, issue, rows, note in [
        ("dim_client", "D04", "zip_code leading zeros", 232, "identifier; keep as text"),
        ("dim_advisor", "D05", "certifications literal 'None'", 6, "real category: no certification"),
        ("dim_security", "D06", "sector blank for ETFs / expense_ratio blank for stocks", 500, "structural nulls"),
        ("dim_security", "D07", "duplicate names on different tickers", 6, "different securities"),
        ("dim_date", "D08", "market holidays marked as trading days", 9, "no holiday calendar in source"),
        ("dim_benchmark", "D09", "benchmark 6 never referenced", 1, "valid unused member"),
        ("fact_transactions", "D11", "security_id/shares/price blank on cash flows", 101597, "structural nulls"),
        ("fact_transactions", "D16", "Advisory Fee debits do not reconcile to fact_fees", 35766,
         "different fee concepts; use fact_fees for revenue"),
        ("fact_portfolio_snapshot", "D20", "extreme YTD returns (<-90% or >100%)", 1475, "internally consistent"),
        ("fact_portfolio_snapshot", "D21", "return_ytd exactly 0.0", 68, "alpha identity holds"),
        ("fact_portfolio_snapshot", "D22", "snapshot months with no fee", 7350, "fee waivers possible; cannot invent"),
        ("dim_client", "D23", "tier differs from current AUM tier", 647, "tier is an onboarding attribute"),
        ("dim_client", "D24", "True/False vs 0/1 boolean encodings", 0, "BI type settings in README_clean"),
        ("fact_transactions", "D25", "Dividend amount = shares*price; wide price range per security", 53864,
         "no dividend-rate or price history to verify"),
        ("dim_advisor", "D26", "book far above aum_target_mm", 25, "target definition unknown"),
    ]:
        log(t, d, issue, "leave as is", rows, note)


def main():
    raw = load_all()
    T = {t: df.copy() for t, df in raw.items()}
    print("raw rows:", {t: len(df) for t, df in raw.items()})

    # order defended in decision_log.md: dims -> key formats -> RI quarantine -> value repairs -> flags
    dedupe_clients(T)
    standardize_state(T)
    fill_risk_profile(T)
    convert_security_id(T)
    quarantine_orphan_clients(T)
    fix_negative_shares(T)
    convert_percent_returns(T)
    standardize_sci_notation(T)
    add_flags(T)
    reconcile(T)
    log_left_as_is()

    step("Row balance and column check: raw = clean + quarantined")
    for t in TABLES:
        q = sum(len(df) for _, df in QUARANTINE.get(t, []))
        print(f"    {t:<26} raw={len(raw[t]):>8,}  clean={len(T[t]):>8,}  quarantined={q:>4}")
        assert len(raw[t]) == len(T[t]) + q, f"{t}: rows lost"
        assert list(T[t].columns[:len(raw[t].columns)]) == list(raw[t].columns), f"{t}: columns changed"
        assert all(c.startswith("flag_") for c in T[t].columns[len(raw[t].columns):])
        assert not T[t][PRIMARY_KEYS[t]].duplicated().any()
        quarantined_keys = set().union(*[set(df[PRIMARY_KEYS[t]]) for _, df in QUARANTINE.get(t, [])])
        assert set(raw[t][PRIMARY_KEYS[t]]) == set(T[t][PRIMARY_KEYS[t]]) | quarantined_keys

    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    for t, df in T.items():
        df.to_csv(CLEAN_DIR / f"{t}.csv", index=False, lineterminator="\n")
    for t, items in QUARANTINE.items():
        key = PRIMARY_KEYS[t]
        for name, q in items:
            # quarantine keeps the row exactly as it arrived (earlier steps may have touched it)
            orig = raw[t].set_index(key).loc[q[key]].reset_index()
            q = pd.concat([orig, q.drop(columns=raw[t].columns).reset_index(drop=True)], axis=1)
            q.to_csv(AUDIT_DIR / f"quarantine_{name}.csv", index=False, lineterminator="\n")
    pd.DataFrame(LOG).to_csv(AUDIT_DIR / "cleaning_log.csv", index=False, lineterminator="\n")
    changes = pd.concat(CHANGES, ignore_index=True)
    # only log changes that survive into the clean tables; quarantined rows are traced in quarantine_*.csv
    survives = pd.concat([changes.key[changes.table == t].isin(T[t][PRIMARY_KEYS[t]]) for t in changes.table.unique()])
    print(f"value changes on rows later quarantined (dropped from value_changes.csv): {(~survives).sum()}")
    changes = changes[survives.sort_index()]
    changes.to_csv(AUDIT_DIR / "value_changes.csv", index=False, lineterminator="\n")

    print(f"\nwrote 8 clean tables to {CLEAN_DIR}")
    print(f"cleaning_log.csv: {len(LOG)} entries; value_changes.csv: {len(changes):,} cell changes")
    print(changes.groupby(["table", "column"]).size().to_string())


if __name__ == "__main__":
    main()

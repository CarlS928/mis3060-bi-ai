"""HW4 Part A - audit every Wildcat Capital table.

Usage:  python scripts/01_profile.py [--data-dir data/raw] [--stage raw]

1. A generic column profile that works on any DataFrame read as text
   (nulls, distinct, value shapes, parse-failure share, whitespace, mixed
   formats, numeric min/max).
2. Findings in four groups, each tagged ERROR / WARN / INFO:
     1 column level   2 single-table rules   3 referential integrity
     4 cross-table business rules
Outputs: reports/profile_<stage>.csv and reports/dq_summary_<stage>.csv
"""
import argparse
import re

import numpy as np
import pandas as pd

from dq_config import (COLUMNS, NATURAL_KEYS, PRIMARY_KEYS, RAW_DIR, RELATIONSHIPS, REPORTS_DIR,
                       is_blank, load_all, parses_as, to_num)

INFER_ORDER = ["bool01", "int", "float", "percent", "date", "bool", "zip"]
FINDINGS = []


def shape_of(s):
    """'2024-01-05' -> '9-9-9', 'Roth IRA' -> 'A A', '9.28%' -> '9.9%'."""
    return s.str.replace(r"\d+", "9", regex=True).str.replace(r"[A-Za-z]+", "A", regex=True)


def infer_type(s):
    vals = s[~is_blank(s)]
    if vals.empty:
        return "empty"
    best, best_share = "text", 0.0
    for kind in INFER_ORDER:
        share = parses_as(vals, kind).mean()
        if share > best_share + 1e-12:
            best, best_share = kind, share
        if share == 1.0:
            return kind
    return best if best_share >= 0.5 else "text"


def profile_column(table, col, s, expected=None):
    n = len(s)
    blank = is_blank(s)
    vals = s[~blank]
    inferred = infer_type(s)
    kind = expected or inferred
    fail = (~parses_as(vals, kind)).sum() if kind not in ("text", "empty") else 0
    shapes = shape_of(vals).value_counts()
    num = to_num(vals)
    return {
        "table": table, "column": col, "rows": n,
        "null_blank": int(blank.sum()), "null_blank_pct": round(100 * blank.mean(), 3) if n else 0,
        "literal_none_nan": int(s.isin(["None", "NaN", "nan", "NULL", "null", "N/A"]).sum()),
        "distinct": int(vals.nunique()),
        "inferred_type": inferred, "expected_type": expected or "",
        "parse_fail": int(fail), "parse_fail_pct": round(100 * fail / len(vals), 3) if len(vals) else 0,
        "n_shapes": int(len(shapes)),
        "top_shapes": "; ".join(f"{k} ({v})" for k, v in shapes.head(4).items()),
        "whitespace_issues": int((s != s.str.strip()).sum() + s.str.contains(r"\s{2,}", regex=True).sum()),
        "numeric_min": num.min() if num.notna().any() else "",
        "numeric_max": num.max() if num.notna().any() else "",
        "top_values": "; ".join(f"{k} ({v})" for k, v in vals.value_counts().head(5).items()),
    }


def add(group, table, column, check, severity, rows, total, example="", detail=""):
    FINDINGS.append({
        "check_group": group, "table": table, "column": column, "check": check, "severity": severity,
        "rows_affected": int(rows), "pct_rows": round(100 * rows / total, 3) if total else 0,
        "example": str(example)[:200], "detail": detail,
    })


def examples(series, k=3):
    return ", ".join(map(str, pd.Series(series).drop_duplicates().head(k).tolist()))


# --- group 1: column level --------------------------------------------------
def column_checks(t, df):
    spec = COLUMNS.get(t, {})
    n = len(df)
    pk = PRIMARY_KEYS.get(t)
    for col in df.columns:
        s, cs = df[col], spec.get(col, {})
        kind = cs.get("type") or infer_type(s)
        blank = is_blank(s)
        if blank.any() and not cs.get("nullable"):
            add(1, t, col, "unexpected blanks", "WARN", blank.sum(), n, detail="column is not declared nullable")
        elif blank.any():
            add(1, t, col, "blanks (declared nullable)", "INFO", blank.sum(), n,
                detail="expected structural nulls; pattern verified in group 2")
        ws = s != s.str.strip()
        if ws.any():
            add(1, t, col, "leading/trailing whitespace", "WARN", ws.sum(), n, examples(s[ws]))
        vals = s[~blank]
        lz = vals.str.fullmatch(r"0\d+")
        if lz.any():
            add(1, t, col, "leading zeros (default numeric parsing would drop them)", "INFO", lz.sum(), n,
                examples(vals[lz]), "keep as text")
        lit = vals.isin(["None", "NaN", "nan", "NULL", "null", "N/A"])
        if lit.any():
            add(1, t, col, "literal null-like string (default read_csv turns it into NaN)", "INFO", lit.sum(), n,
                examples(vals[lit]), "check whether it is a real category before treating it as missing")
        if kind != "text":
            bad = ~parses_as(vals, kind)
            if bad.any():
                sev = "ERROR" if col == pk or col.endswith("_id") or bad.mean() > 0.001 or kind == "date" else "WARN"
                shapes = shape_of(vals[bad]).value_counts()
                add(1, t, col, f"type validity: not a valid {kind}", sev, bad.sum(), n, examples(vals[bad]),
                    "bad shapes: " + "; ".join(f"{k} ({v})" for k, v in shapes.head(4).items()))
            if kind == "float":
                sci = vals.str.contains(r"[eE]", regex=True)
                if sci.any():
                    add(1, t, col, "mixed formats: scientific notation", "WARN", sci.sum(), n, examples(vals[sci]),
                        "parses as a number, but format differs from the rest of the column")
                pct = parses_as(vals, "percent")
                if pct.any():
                    add(1, t, col, "mixed formats: percent string in decimal column", "ERROR", pct.sum(), n,
                        examples(vals[pct]), "'9.28%' means 0.0928; numeric parsing fails or is off by 100x")
            if kind == "int":
                f0 = vals.str.fullmatch(r"-?\d+\.0+")
                if f0.any():
                    add(1, t, col, "integer stored as float text ('45.0')", "ERROR", f0.sum(), n, examples(vals[f0]),
                        "joins on text keys fail: '45.0' != '45'")
        # allowed values
        if "allowed" in cs:
            bad = ~vals.isin(cs["allowed"])
            if bad.any():
                add(1, t, col, "value not in allowed list", "ERROR", bad.sum(), n,
                    "; ".join(f"{k} ({v})" for k, v in vals[bad].value_counts().head(8).items()))
        if "pattern" in cs:
            bad = ~vals.str.fullmatch(cs["pattern"])
            if bad.any():
                add(1, t, col, f"pattern {cs['pattern']} violated", "WARN", bad.sum(), n, examples(vals[bad]))
        # ranges
        if kind in ("int", "float") and ("min" in cs or "max" in cs):
            num = to_num(vals)
            out = pd.Series(False, index=num.index)
            if "min" in cs:
                out |= num < cs["min"]
            if "max" in cs:
                out |= num > cs["max"]
            if out.any():
                add(1, t, col, f"out of range [{cs.get('min', '-inf')}, {cs.get('max', 'inf')}]", "ERROR",
                    out.sum(), n, examples(vals[out]))
        if kind == "date" and ("min" in cs or "max" in cs):
            ok = parses_as(vals, "date")
            d = vals[ok]
            out = (d < cs.get("min", "0000")) | (d > cs.get("max", "9999"))
            if out.any():
                add(1, t, col, "date out of range", "ERROR", out.sum(), n, examples(d[out]))
        # suspicious repeated value in a continuous column (sentinel / floor)
        if kind == "float" and vals.nunique() > 0.5 * len(vals) > 0:
            vc = vals.value_counts()
            hot = vc[vc >= 20]
            if len(hot):
                add(1, t, col, "suspicious repeated values in continuous column (>=20x)", "WARN", hot.sum(), n,
                    "; ".join(f"{k} ({v})" for k, v in hot.head(6).items()),
                    f"{len(hot)} distinct values; possible placeholder, floor or default value")
    # key uniqueness
    if pk:
        dup = df[pk].duplicated(keep=False)
        add(1, t, pk, "primary key uniqueness", "ERROR" if dup.any() else "INFO", dup.sum(), n,
            examples(df.loc[dup, pk]), "duplicated key values" if dup.any() else "PK unique and non-blank")


# --- group 2: single-table rules -------------------------------------------
def single_table_checks(T):
    for t, df in T.items():
        n = len(df)
        pk = PRIMARY_KEYS.get(t)
        non_key = [c for c in df.columns if c != pk]
        d = df.duplicated(subset=non_key, keep="first")
        add(2, t, "(all non-key)", "exact duplicate rows (ignoring PK)", "ERROR" if d.any() else "INFO", d.sum(), n,
            examples(df.loc[d, pk]) if pk else "")
        if t in NATURAL_KEYS:
            nk = NATURAL_KEYS[t]
            dd = df.duplicated(subset=nk, keep="first")
            diffs = ""
            if dd.any():
                firsts = df[~df.duplicated(subset=nk, keep="first")].set_index(nk)
                later = df[dd].set_index(nk)
                changed = [c for c in df.columns if c not in nk and c != pk
                           and (later[c] != firsts.loc[later.index, c].values).any()]
                diffs = "columns that differ inside the group: " + (", ".join(changed) or "none")
            add(2, t, "+".join(nk), "near-duplicate (same natural key, different id)",
                "ERROR" if dd.any() else "INFO", dd.sum(), n, examples(df.loc[dd, pk]) if pk else "", diffs)

    # dim_client: near-duplicate pairs whose last names differ by one trailing character
    c = T["dim_client"]
    nk = NATURAL_KEYS["dim_client"]
    g = c.merge(c, on=nk, suffixes=("", "_o"))
    g = g[to_num(g.client_id) < to_num(g.client_id_o)]
    short = np.where(g.last_name.str.len() < g.last_name_o.str.len(), g.last_name, g.last_name_o)
    long_ = np.where(g.last_name.str.len() < g.last_name_o.str.len(), g.last_name_o, g.last_name)
    one_char = [len(lg) - len(sh) == 1 and lg.startswith(sh) for sh, lg in zip(short, long_)]
    pairs = g[one_char]
    if len(pairs):
        add(2, "dim_client", "last_name", "near-duplicate pair: last_name differs by one trailing character", "ERROR",
            len(pairs), len(c), "; ".join(f"{a}/{b} ({x}/{y})" for a, b, x, y in
                                       pairs[["client_id", "client_id_o", "last_name", "last_name_o"]].head(3).values),
            "higher ids of each pair: " + examples(pairs.client_id_o.astype(int).sort_values(), 30))
    # tier must agree with initial_aum band
    aum = to_num(c.initial_aum)
    band = pd.cut(aum, [0, 500_000, 5_000_000, np.inf], labels=["Retail", "HNW", "UHNW"], right=False).astype(str)
    bad = band != c.client_tier
    add(2, "dim_client", "client_tier", "tier contradicts initial_aum band (<500k / 500k-5M / >=5M)",
        "WARN" if bad.any() else "INFO", bad.sum(), len(c), examples(c.loc[bad, "client_id"]))
    start_age = to_num(c.age) - (pd.Timestamp("2024-12-31") - pd.to_datetime(c.client_since)).dt.days / 365.25
    bad = start_age < 18
    add(2, "dim_client", "age/client_since", "client would have been a minor at client_since",
        "WARN" if bad.any() else "INFO", bad.sum(), len(c), detail=f"min age at onboarding {start_age.min():.1f}")
    full = c.state.str.len() > 2
    if full.any():
        add(2, "dim_client", "state", "state written as full name instead of 2-letter code", "ERROR", full.sum(),
            len(c), "; ".join(f"{k} ({v})" for k, v in c.state[full].value_counts().items()))

    # dim_date: derived attributes must agree with the date itself
    dd = T["dim_date"]
    dt = pd.to_datetime(dd.date, errors="coerce")
    derived = {
        "year": dt.dt.year, "quarter": dt.dt.quarter, "month": dt.dt.month, "week_of_year": dt.dt.isocalendar().week,
        "is_month_end": dt.dt.is_month_end.astype(int), "is_quarter_end": dt.dt.is_quarter_end.astype(int),
        "is_year_end": dt.dt.is_year_end.astype(int),
    }
    for col, exp in derived.items():
        bad = to_num(dd[col]) != exp.astype(float)
        add(2, "dim_date", col, f"{col} contradicts date", "ERROR" if bad.any() else "INFO", bad.sum(), len(dd))
    for col, exp in {"month_name": dt.dt.month_name(), "day_of_week": dt.dt.day_name()}.items():
        bad = dd[col] != exp
        add(2, "dim_date", col, f"{col} contradicts date", "ERROR" if bad.any() else "INFO", bad.sum(), len(dd))
    full_range = pd.date_range(dt.min(), dt.max())
    add(2, "dim_date", "date", "calendar gaps", "ERROR" if len(full_range) != dt.nunique() else "INFO",
        len(full_range) - dt.nunique(), len(dd), detail=f"{dt.min().date()} to {dt.max().date()}")
    weekday = (dt.dt.dayofweek < 5).astype(int)
    add(2, "dim_date", "is_trading_day", "is_trading_day differs from Mon-Fri",
        "WARN" if (to_num(dd.is_trading_day) != weekday).any() else "INFO",
        (to_num(dd.is_trading_day) != weekday).sum(), len(dd))
    hol = dd.date.str[5:].isin(["01-01", "07-04", "12-25"]) & (weekday == 1) & (dd.is_trading_day == "1")
    add(2, "dim_date", "is_trading_day", "market holidays (Jan 1, Jul 4, Dec 25) marked as trading days", "INFO",
        hol.sum(), len(dd), examples(dd.date[hol]), "flag is weekday-only; NYSE holidays are not excluded")

    # dim_security: ETFs carry expense ratio but no sector; stocks the reverse
    s = T["dim_security"]
    etf = s.is_etf == "True"
    bad = (etf & (~is_blank(s.sector) | is_blank(s.expense_ratio_bps))) | \
          (~etf & (is_blank(s.sector) | ~is_blank(s.expense_ratio_bps)))
    add(2, "dim_security", "sector/expense_ratio_bps", "null pattern vs is_etf (ETF: no sector, has expense ratio)",
        "ERROR" if bad.any() else "INFO", bad.sum(), len(s),
        detail=f"{(etf & is_blank(s.sector)).sum()} ETF blank sectors, {(~etf & is_blank(s.expense_ratio_bps)).sum()}"
               " stock blank expense ratios are structural")
    dn = s.name.duplicated(keep=False)
    add(2, "dim_security", "name", "same security name on different tickers", "INFO", dn.sum(), len(s),
        examples(s.name[dn]), "tickers differ; generic issuer names, not duplicates")

    # fact_fees: amount = aum_basis * bps / 10000 / 12
    f = T["fact_fees"]
    calc = (to_num(f.aum_basis) * to_num(f.bps_charged) / 10000 / 12).round(2)
    bad = (calc - to_num(f.amount)).abs() > 0.011
    add(2, "fact_fees", "amount", "amount != round(aum_basis*bps_charged/10000/12, 2)",
        "ERROR" if bad.any() else "INFO", bad.sum(), len(f), examples(f.fee_id[bad]),
        f"max abs diff {(calc - to_num(f.amount)).abs().max():.4f}")
    bad = f.fee_date.str[8:] != "01"
    add(2, "fact_fees", "fee_date", "fee_date not the first of the month", "WARN" if bad.any() else "INFO",
        bad.sum(), len(f))

    # fact_portfolio_snapshot
    p = T["fact_portfolio_snapshot"]
    sd = pd.to_datetime(p.snapshot_date, errors="coerce")
    for col, exp in {"year": sd.dt.year, "month": sd.dt.month}.items():
        bad = to_num(p[col]) != exp
        add(2, "fact_portfolio_snapshot", col, f"{col} contradicts snapshot_date",
            "ERROR" if bad.any() else "INFO", bad.sum(), len(p))
    r = to_num(p.return_ytd)
    pct = parses_as(p.return_ytd, "percent")
    r_fixed = r.where(~pct, pd.to_numeric(p.return_ytd.str.rstrip("%"), errors="coerce") / 100)
    resid = (r_fixed - to_num(p.benchmark_return_ytd) - to_num(p.active_alpha_ytd)).abs()
    add(2, "fact_portfolio_snapshot", "active_alpha_ytd", "alpha != return_ytd - benchmark_return_ytd (|diff|>1e-5)",
        "WARN" if (resid > 1e-5).any() else "INFO", (resid > 1e-5).sum(), len(p),
        detail=f"if percent strings are read as value/100: max residual {resid.max():.6f}; "
               f"{(resid[pct] > 1e-5).sum()} of {pct.sum()} percent rows differ only by 2-dp rounding")
    deep = r_fixed < -0.9
    add(2, "fact_portfolio_snapshot", "return_ytd", "YTD return below -90%", "WARN", deep.sum(), len(p),
        examples(p.return_ytd[deep]), "plausible only for near-depleted accounts; see aum floor")
    big = r_fixed > 1
    add(2, "fact_portfolio_snapshot", "return_ytd", "YTD return above +100%", "WARN", big.sum(), len(p),
        examples(p.return_ytd[big]), "mostly recoveries from a $1,000 balance; ratio maths, not a typo")

    # fact_transactions
    x = T["fact_transactions"]
    cash = x.txn_type.isin(["Deposit", "Withdrawal", "Advisory Fee"])
    nulls = is_blank(x.security_id) & is_blank(x.shares) & is_blank(x.price)
    bad = cash != nulls
    add(2, "fact_transactions", "security_id/shares/price", "blank iff cash-flow txn_type",
        "ERROR" if bad.any() else "INFO", bad.sum(), len(x),
        detail=f"{nulls.sum()} structural blanks for Deposit/Withdrawal/Advisory Fee")
    sh, pr, am = to_num(x.shares), to_num(x.price), to_num(x.amount)
    neg = sh < 0
    add(2, "fact_transactions", "shares", "negative shares (sign rule: direction is in txn_type)", "ERROR",
        neg.sum(), len(x), examples(x.txn_id[neg]),
        f"by type: {x.txn_type[neg].value_counts().to_dict()}; |shares|*price matches amount on "
        f"{((sh[neg].abs() * pr[neg] - am[neg]).abs() <= 0.01).sum()} of {neg.sum()}")
    bad = (sh.abs() * pr - am).abs() > 0.01
    add(2, "fact_transactions", "amount", "amount != |shares| * price (tolerance 0.01)",
        "ERROR" if bad.any() else "INFO", bad.sum(), len(x), examples(x.txn_id[bad]))
    bad = (sh * pr - am).abs() > 0.01
    add(2, "fact_transactions", "amount", "amount != shares * price as stored (signed)",
        "ERROR" if bad.any() else "INFO", bad.sum(), len(x), detail="every mismatch is a negative-share Buy")


# --- group 3: referential integrity -----------------------------------------
def norm_key(s):
    """Compare keys the way a BI join would after typing: '45.0' -> '45'."""
    return s.str.strip().str.replace(r"\.0+$", "", regex=True)


def ri_checks(T):
    for ft, fc, dt, dc in RELATIONSHIPS:
        f, d = T[ft], T[dt]
        keys = f[fc][~is_blank(f[fc])]
        raw_orphan = ~keys.isin(set(d[dc]))
        orphan = ~norm_key(keys).isin(set(norm_key(d[dc])))
        add(3, ft, fc, f"FK -> {dt}.{dc}: orphan keys", "ERROR" if orphan.any() else "INFO", orphan.sum(), len(f),
            examples(keys[orphan]), f"{keys[orphan].nunique()} distinct orphan keys; blank FK {is_blank(f[fc]).sum()}")
        if raw_orphan.sum() > orphan.sum():
            extra = raw_orphan & ~orphan
            add(3, ft, fc, f"FK -> {dt}.{dc}: text-exact join fails (key format differs)", "ERROR", extra.sum(),
                len(f), examples(keys[extra]), "matches only after '45.0' -> '45'")
    # unreferenced dimension members
    used = {}
    for ft, fc, dt, dc in RELATIONSHIPS:
        if dt == "dim_date":
            continue
        used.setdefault((dt, dc), set()).update(norm_key(T[ft][fc]))
    for (dt, dc), u in used.items():
        unused = ~norm_key(T[dt][dc]).isin(u)
        add(3, dt, dc, "dimension rows never referenced by any table", "WARN" if dt == "dim_client" else "INFO",
            unused.sum(), len(T[dt]), examples(T[dt].loc[unused, dc], 30))


# --- group 4: cross-table business rules ------------------------------------
def cross_table_checks(T):
    c, a = T["dim_client"], T["dim_advisor"]
    for ft in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
        f = T[ft]
        m = f[["client_id", "advisor_id"]].merge(c[["client_id", "advisor_id"]], on="client_id", suffixes=("", "_c"))
        bad = m.advisor_id != m.advisor_id_c
        add(4, ft, "advisor_id", "advisor_id differs from dim_client.advisor_id", "ERROR" if bad.any() else "INFO",
            bad.sum(), len(f))
        dcol = {"fact_fees": "fee_date", "fact_portfolio_snapshot": "snapshot_date",
                "fact_transactions": "txn_date"}[ft]
        m = f[["client_id", dcol]].merge(c[["client_id", "client_since"]], on="client_id")
        bad = m[dcol] < m.client_since.str[:7] + "-01"
        add(4, ft, dcol, "fact dated before client_since month", "ERROR" if bad.any() else "INFO", bad.sum(), len(f))

    p, fe, x = T["fact_portfolio_snapshot"], T["fact_fees"], T["fact_transactions"]
    m = p.merge(c[["client_id", "primary_account_type", "risk_profile"]], on="client_id")
    bad = m.account_type != m.primary_account_type
    add(4, "fact_portfolio_snapshot", "account_type", "account_type differs from client primary_account_type",
        "ERROR" if bad.any() else "INFO", bad.sum(), len(p))
    known = m[~is_blank(m.risk_profile)]
    mapping = known.groupby("risk_profile").benchmark_id.agg(lambda v: v.mode()[0])
    bad = known.benchmark_id != known.risk_profile.map(mapping)
    add(4, "fact_portfolio_snapshot", "benchmark_id", "benchmark inconsistent with client risk_profile",
        "ERROR" if bad.any() else "INFO", bad.sum(), len(p), detail="mapping " + str(mapping.to_dict()))
    unk = m[is_blank(m.risk_profile)]
    add(4, "dim_client", "risk_profile", "blank risk_profile clients: benchmark used in snapshots", "WARN",
        unk.client_id.nunique(), len(c), str(unk.benchmark_id.value_counts().to_dict()),
        "benchmark 3 is the Balanced benchmark, but it may also be a system default - not proof")
    clients_per_bm = m.groupby("client_id").benchmark_id.nunique()
    add(4, "fact_portfolio_snapshot", "benchmark_id", "client switches benchmark over time", "INFO",
        (clients_per_bm > 1).sum(), m.client_id.nunique())

    # fee basis equals the snapshot AUM of the same client-month
    j = fe.merge(p[["client_id", "snapshot_date", "aum"]], left_on=["client_id", "fee_date"],
                 right_on=["client_id", "snapshot_date"], how="left")
    add(4, "fact_fees", "aum_basis", "fee has no snapshot for the same client-month",
        "ERROR" if j.aum.isna().any() else "INFO", j.aum.isna().sum(), len(fe))
    bad = j.aum.notna() & ((to_num(j.aum_basis) - to_num(j.aum)).abs() > 0.005)
    add(4, "fact_fees", "aum_basis", "aum_basis != snapshot aum (same client-month)",
        "ERROR" if bad.any() else "INFO", bad.sum(), len(fe))
    j = p.merge(fe[["client_id", "fee_date"]].drop_duplicates().assign(has_fee=1),
                left_on=["client_id", "snapshot_date"], right_on=["client_id", "fee_date"], how="left")
    nofee = j.has_fee.isna()
    add(4, "fact_portfolio_snapshot", "(client-month)", "snapshot month with no fee charged", "WARN", nofee.sum(),
        len(p), detail=f"{j.client_id[nofee].nunique()} clients affected; fee may be waived or missing")

    # snapshot window vs is_active
    last = p.groupby("client_id").snapshot_date.max()
    end = p.snapshot_date.max()
    cc = c.set_index("client_id").join(last.rename("last"), how="inner")
    bad = (cc.is_active == "True") != (cc["last"] == end)
    add(4, "dim_client", "is_active", f"is_active disagrees with snapshots reaching {end}",
        "WARN" if bad.any() else "INFO", bad.sum(), len(c))
    xm = x.merge(cc[["is_active", "last"]], left_on="client_id", right_index=True)
    after = xm.txn_date.str[:7] + "-01" > xm["last"]
    add(4, "fact_transactions", "txn_date", "transaction after an inactive client's last snapshot month", "WARN",
        after.sum(), len(x), examples(xm.txn_id[after]),
        f"{xm.client_id[after].nunique()} clients; activity on a closed account or a missing snapshot")

    # trades on non-trading days
    dd = T["dim_date"]
    td = x.merge(dd[["date", "is_trading_day"]], left_on="txn_date", right_on="date", how="left")
    trade = td.txn_type.isin(["Buy", "Sell"])
    bad = trade & (td.is_trading_day == "0")
    add(4, "fact_transactions", "txn_date", "Buy/Sell dated on a non-trading day (weekend)", "WARN", bad.sum(),
        len(x), examples(td.txn_id[bad]), f"{100 * bad.sum() / trade.sum():.1f}% of trades")
    other = ~trade & ~td.txn_type.isin(["Deposit", "Withdrawal"]) & (td.is_trading_day == "0")
    add(4, "fact_transactions", "txn_date", "Dividend/Advisory Fee dated on a weekend", "INFO", other.sum(), len(x))

    # Advisory Fee transactions vs fact_fees (two systems describing fees)
    af = x[x.txn_type == "Advisory Fee"].assign(ym=lambda d: d.txn_date.str[:7], amt=lambda d: to_num(d.amount))
    fm = fe.assign(ym=fe.fee_date.str[:7], amt=to_num(fe.amount)).groupby(["client_id", "ym"]).amt.sum()
    j = af.groupby(["client_id", "ym"]).amt.sum().to_frame("txn").join(fm.rename("fees"), how="left")
    match = (j.txn - j.fees).abs() <= 0.01
    add(4, "fact_transactions", "amount", "Advisory Fee debits vs fact_fees total for same client-month", "INFO",
        (~match).sum(), len(j), detail=f"{match.sum()} of {len(j)} client-months match; median ratio "
                                       f"{(j.txn / j.fees).median():.2f}; the two do not describe the same charge")

    # tier vs actual AUM (snapshot) - drift since onboarding
    lp = p.sort_values("snapshot_date").groupby("client_id").aum.last().pipe(to_num)
    band = pd.cut(lp, [0, 500_000, 5_000_000, np.inf], labels=["Retail", "HNW", "UHNW"], right=False).astype(str)
    cc = c.set_index("client_id").join(band.rename("band"), how="inner")
    bad = cc.client_tier != cc.band
    add(4, "dim_client", "client_tier", "tier differs from tier implied by latest snapshot AUM", "INFO", bad.sum(),
        len(c), detail="tier is set at onboarding; drift is expected")

    # advisor book vs target
    book = p[p.snapshot_date == end].assign(aum=lambda d: to_num(d.aum)).groupby("advisor_id").aum.sum() / 1e6
    aa = a.set_index("advisor_id").join(book.rename("book"))
    add(4, "dim_advisor", "aum_target_mm", "advisor latest AUM book vs aum_target_mm", "INFO",
        (aa.book > to_num(aa.aum_target_mm)).sum(), len(a),
        detail=f"book/target ratio median {(aa.book / to_num(aa.aum_target_mm)).median():.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(RAW_DIR))
    ap.add_argument("--stage", default="raw")
    args = ap.parse_args()

    T = load_all(args.data_dir)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    for t, df in T.items():
        print(f"profiling {t:<26} {len(df):>8,} rows x {df.shape[1]} cols")
        for col in df.columns:
            rows.append(profile_column(t, col, df[col], COLUMNS.get(t, {}).get(col, {}).get("type")))
        column_checks(t, df)
    profile = pd.DataFrame(rows)

    single_table_checks(T)
    ri_checks(T)
    cross_table_checks(T)
    summary = pd.DataFrame(FINDINGS)
    summary.insert(0, "stage", args.stage)
    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    summary = summary.sort_values(["check_group", "severity", "table"], key=lambda s: s.map(order) if s.name == "severity" else s)

    profile.to_csv(REPORTS_DIR / f"profile_{args.stage}.csv", index=False, lineterminator="\n")
    summary.to_csv(REPORTS_DIR / f"dq_summary_{args.stage}.csv", index=False, lineterminator="\n")

    print(f"\n{len(profile)} columns profiled -> reports/profile_{args.stage}.csv")
    print(f"{len(summary)} findings -> reports/dq_summary_{args.stage}.csv")
    print(summary.groupby(["check_group", "severity"]).size().unstack(fill_value=0).to_string())
    print("\nERROR / WARN findings:")
    hit = summary[summary.severity.ne("INFO") & summary.rows_affected.gt(0)]
    for r in hit.itertuples():
        print(f"  [{r.severity:<5}] G{r.check_group} {r.table}.{r.column}: {r.check} -> {r.rows_affected:,}")


if __name__ == "__main__":
    main()

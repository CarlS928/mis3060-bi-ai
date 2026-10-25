"""Shared schema metadata for the Wildcat Capital data-quality scripts.

The profiler (01_profile.py) is generic: it works on any table. This file only
*declares* what each table is supposed to look like (expected types, keys,
allowed values, ranges, relationships) so the checks have something to compare
against. Nothing in here changes data.
"""
from pathlib import Path

import pandas as pd

HW_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = HW_DIR / "data" / "raw"
CLEAN_DIR = HW_DIR / "data" / "clean"
AUDIT_DIR = HW_DIR / "data" / "audit"
REPORTS_DIR = HW_DIR / "reports"

TABLES = [
    "dim_advisor", "dim_benchmark", "dim_client", "dim_date", "dim_security",
    "fact_fees", "fact_portfolio_snapshot", "fact_transactions",
]


def read_table(name, data_dir=RAW_DIR):
    """Read one table as text: no type inference, no NA conversion."""
    return pd.read_csv(Path(data_dir) / f"{name}.csv", dtype=str, keep_default_na=False)


def load_all(data_dir=RAW_DIR):
    return {t: read_table(t, data_dir) for t in TABLES}


# --- type parsing (text in, boolean mask out) ------------------------------
TYPE_PATTERNS = {
    "int": r"-?\d+",
    "float": r"-?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?",
    "date": r"\d{4}-\d{2}-\d{2}",
    "bool": r"True|False",
    "bool01": r"0|1",
    "zip": r"\d{5}",
    "percent": r"-?\d+(\.\d+)?%",
}


def is_blank(s):
    return s.str.strip() == ""


def parses_as(s, kind):
    """True where a text value is a valid literal of `kind` (blanks -> False)."""
    if kind == "text":
        return ~is_blank(s)
    ok = s.str.fullmatch(TYPE_PATTERNS[kind])
    if kind == "date":
        ok &= pd.to_datetime(s.where(ok), format="%Y-%m-%d", errors="coerce").notna()
    return ok.fillna(False)


def to_num(s):
    return pd.to_numeric(s.where(~is_blank(s)), errors="coerce")


# --- column-level expectations ---------------------------------------------
# type: int | float | date | bool | bool01 | zip | text
# nullable: blanks are allowed by design (conditional nulls are checked by
#           the row rules, e.g. sector is blank only for ETFs)
US_STATES = sorted("""AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS
MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC""".split())

COLUMNS = {
    "dim_advisor": {
        "advisor_id": {"type": "int"},
        "first_name": {"type": "text"},
        "last_name": {"type": "text"},
        "region": {"type": "text", "allowed": ["Northeast", "Mid-Atlantic", "Southeast", "Midwest", "West", "Southwest"]},
        "years_experience": {"type": "int", "min": 0, "max": 60},
        "aum_target_mm": {"type": "int", "min": 1},
        "certifications": {"type": "text"},
    },
    "dim_benchmark": {
        "benchmark_id": {"type": "int"},
        "name": {"type": "text"},
        "asset_class": {"type": "text"},
        "ticker_proxy": {"type": "text"},
    },
    "dim_client": {
        "client_id": {"type": "int"},
        "first_name": {"type": "text"},
        "last_name": {"type": "text"},
        "age": {"type": "int", "min": 18, "max": 110},
        "city": {"type": "text"},
        "state": {"type": "text", "allowed": US_STATES},
        "zip_code": {"type": "zip"},
        # "Unknown" is the documented not-on-file code (decision D03): a valid value, but still missing data
        "risk_profile": {"type": "text", "allowed": ["Conservative", "Moderately Conservative", "Balanced",
                                                     "Moderately Aggressive", "Aggressive", "Unknown"],
                         "missing_tokens": ["Unknown"]},
        "client_tier": {"type": "text", "allowed": ["Retail", "HNW", "UHNW"]},
        "primary_account_type": {"type": "text", "allowed": ["Taxable", "IRA", "Roth IRA", "Trust", "529"]},
        "initial_aum": {"type": "float", "min": 0.01},
        "client_since": {"type": "date", "min": "2000-01-01", "max": "2024-12-31"},
        "advisor_id": {"type": "int"},
        "is_active": {"type": "bool"},
    },
    "dim_date": {
        "date_id": {"type": "int"},
        "date": {"type": "date", "min": "2020-01-01", "max": "2024-12-31"},
        "year": {"type": "int", "min": 2020, "max": 2024},
        "quarter": {"type": "int", "min": 1, "max": 4},
        "month": {"type": "int", "min": 1, "max": 12},
        "month_name": {"type": "text", "allowed": ["January", "February", "March", "April", "May", "June", "July",
                                                   "August", "September", "October", "November", "December"]},
        "week_of_year": {"type": "int", "min": 1, "max": 53},
        "day_of_week": {"type": "text", "allowed": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
                                                    "Saturday", "Sunday"]},
        "is_month_end": {"type": "bool01"},
        "is_quarter_end": {"type": "bool01"},
        "is_year_end": {"type": "bool01"},
        "is_trading_day": {"type": "bool01"},
    },
    "dim_security": {
        "security_id": {"type": "int"},
        "ticker": {"type": "text", "pattern": r"[A-Z]{1,5}"},
        "name": {"type": "text"},
        "asset_class": {"type": "text", "allowed": ["Equity", "Fixed Income", "Alternative", "Cash Equivalent"]},
        "sector": {"type": "text", "nullable": True},
        "benchmark_id": {"type": "int"},
        "is_etf": {"type": "bool"},
        "expense_ratio_bps": {"type": "float", "nullable": True, "min": 0, "max": 300},
    },
    "fact_fees": {
        "fee_id": {"type": "int"},
        "client_id": {"type": "int"},
        "advisor_id": {"type": "int"},
        "fee_date": {"type": "date", "min": "2020-01-01", "max": "2024-12-31"},
        "fee_type": {"type": "text", "allowed": ["Management", "Advisory", "Custodial", "Performance"]},
        "aum_basis": {"type": "float", "min": 0.01},
        "bps_charged": {"type": "float", "min": 0, "max": 300},
        "amount": {"type": "float", "min": 0},
    },
    "fact_portfolio_snapshot": {
        "snapshot_id": {"type": "int"},
        "client_id": {"type": "int"},
        "advisor_id": {"type": "int"},
        "benchmark_id": {"type": "int"},
        "snapshot_date": {"type": "date", "min": "2020-01-01", "max": "2024-12-31"},
        "year": {"type": "int", "min": 2020, "max": 2024},
        "month": {"type": "int", "min": 1, "max": 12},
        "aum": {"type": "float", "min": 0},
        "return_ytd": {"type": "float", "min": -1},          # cannot lose more than 100%
        "benchmark_return_ytd": {"type": "float", "min": -1},
        "active_alpha_ytd": {"type": "float"},
        "cash_pct": {"type": "float", "min": 0, "max": 1},
        "account_type": {"type": "text", "allowed": ["Taxable", "IRA", "Roth IRA", "Trust", "529"]},
    },
    "fact_transactions": {
        "txn_id": {"type": "int"},
        "client_id": {"type": "int"},
        "advisor_id": {"type": "int"},
        "security_id": {"type": "int", "nullable": True},
        "txn_date": {"type": "date", "min": "2020-01-01", "max": "2024-12-31"},
        "txn_type": {"type": "text", "allowed": ["Buy", "Sell", "Dividend", "Deposit", "Withdrawal", "Advisory Fee"]},
        "shares": {"type": "float", "nullable": True, "min": 0.0001},   # sign rule: direction lives in txn_type
        "price": {"type": "float", "nullable": True, "min": 0.01},
        "amount": {"type": "float", "min": 0.01},
    },
}

PRIMARY_KEYS = {
    "dim_advisor": "advisor_id", "dim_benchmark": "benchmark_id", "dim_client": "client_id",
    "dim_date": "date_id", "dim_security": "security_id", "fact_fees": "fee_id",
    "fact_portfolio_snapshot": "snapshot_id", "fact_transactions": "txn_id",
}

# Business (natural) keys: a second row with the same values is a duplicate
# even when the surrogate id differs.
NATURAL_KEYS = {
    "dim_client": ["first_name", "age", "city", "state", "zip_code", "initial_aum", "client_since", "advisor_id"],
    "dim_security": ["ticker"],
    "dim_date": ["date"],
    "fact_fees": ["client_id", "fee_date", "fee_type"],
    "fact_portfolio_snapshot": ["client_id", "snapshot_date"],
}

# (fact table, fact column, dim table, dim column)
RELATIONSHIPS = [
    ("dim_client", "advisor_id", "dim_advisor", "advisor_id"),
    ("dim_security", "benchmark_id", "dim_benchmark", "benchmark_id"),
    ("fact_fees", "client_id", "dim_client", "client_id"),
    ("fact_fees", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_portfolio_snapshot", "client_id", "dim_client", "client_id"),
    ("fact_portfolio_snapshot", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_portfolio_snapshot", "benchmark_id", "dim_benchmark", "benchmark_id"),
    ("fact_transactions", "client_id", "dim_client", "client_id"),
    ("fact_transactions", "advisor_id", "dim_advisor", "advisor_id"),
    ("fact_transactions", "security_id", "dim_security", "security_id"),
    # date joins
    ("fact_fees", "fee_date", "dim_date", "date"),
    ("fact_portfolio_snapshot", "snapshot_date", "dim_date", "date"),
    ("fact_transactions", "txn_date", "dim_date", "date"),
]

# Wildcat Capital: clean data set

Produced by `scripts/02_clean.py` from `data/raw/`. File names and columns match the raw extract; the only additions are `flag_*` columns (0/1). Every change is traced in `data/audit/` (`cleaning_log.csv`, `value_changes.csv`, `quarantine_*.csv`). Decision IDs (D01…) refer to `decision_log.md`.

| File | Raw rows | Clean rows | Quarantined | Added columns |
|---|---:|---:|---:|---|
| dim_advisor.csv | 25 | 25 | 0 | none |
| dim_benchmark.csv | 8 | 8 | 0 | none |
| dim_client.csv | 2,525 | 2,500 | 25 | none |
| dim_date.csv | 1,827 | 1,827 | 0 | none |
| dim_security.csv | 500 | 500 | 0 | none |
| fact_fees.csv | 122,197 | 122,197 | 0 | flag_aum_floor |
| fact_portfolio_snapshot.csv | 129,547 | 129,547 | 0 | flag_aum_floor |
| fact_transactions.csv | 298,772 | 298,572 | 200 | flag_non_trading_day, flag_after_last_snapshot |

## Relationships (star schema)

All relationships are many-to-one from fact (or snowflaked dimension) to dimension, with single-direction filtering. After cleaning, every non-blank key matches 100% (see `reports/data_quality_scorecard.csv`).

| From (many) | To (one) | Notes |
|---|---|---|
| fact_fees.client_id | dim_client.client_id | |
| fact_fees.advisor_id | dim_advisor.advisor_id | always equals the client's advisor |
| fact_fees.fee_date | dim_date.date | always the 1st of the month |
| fact_portfolio_snapshot.client_id | dim_client.client_id | one row per client per month |
| fact_portfolio_snapshot.advisor_id | dim_advisor.advisor_id | |
| fact_portfolio_snapshot.benchmark_id | dim_benchmark.benchmark_id | driven by the client's risk_profile |
| fact_portfolio_snapshot.snapshot_date | dim_date.date | 1st of the month |
| fact_transactions.client_id | dim_client.client_id | |
| fact_transactions.advisor_id | dim_advisor.advisor_id | |
| fact_transactions.security_id | dim_security.security_id | **blank on 101,597 cash-flow rows** (Deposit/Withdrawal/Advisory Fee) |
| fact_transactions.txn_date | dim_date.date | daily grain |
| dim_client.advisor_id | dim_advisor.advisor_id | snowflake; or flatten advisor onto the client |
| dim_security.benchmark_id | dim_benchmark.benchmark_id | snowflake |

`dim_benchmark` is reached by two paths (snapshot → benchmark, and transaction → security → benchmark). Make only one of them active in Power BI, or the model becomes ambiguous.

`fact_fees` and `fact_portfolio_snapshot` share the grain client × month: `fee_date = snapshot_date` and `aum_basis = aum` on 100% of fees.

## Column-type settings for a BI tool

Set types explicitly; do not let the tool auto-detect.

| Column(s) | Type | Why |
|---|---|---|
| all `*_id` columns | Whole number | `security_id` is now `45`, not `45.0` |
| `dim_client.zip_code` | **Text** | 232 zips start with 0 (e.g. 03897) |
| `dim_date.date`, `fee_date`, `snapshot_date`, `txn_date`, `client_since` | Date (ISO `YYYY-MM-DD`) | |
| `dim_client.is_active`, `dim_security.is_etf` | True/False (Boolean) | stored as `True`/`False` |
| `dim_date.is_month_end`, `is_quarter_end`, `is_year_end`, `is_trading_day`, all `flag_*` | Whole number 0/1 (or Boolean) | stored as `0`/`1` |
| `initial_aum`, `aum`, `aum_basis`, `amount`, `price` | Fixed decimal / currency | |
| `shares` | Decimal (4 dp) | always positive; direction is in `txn_type` |
| `return_ytd`, `benchmark_return_ytd`, `active_alpha_ytd`, `cash_pct` | Decimal, format as % | stored as fractions (0.0928 = 9.28%) |
| `bps_charged`, `expense_ratio_bps` | Decimal | basis points |
| `dim_client.primary_account_type`, `account_type` | **Text** | the value `529` is a plan name, not a number |
| `dim_advisor.certifications` | **Text** | `None` means "no certification"; make sure the loader does not turn it into null |

## Flag columns added

| Column | Table | Rows = 1 | Meaning |
|---|---|---:|---|
| `flag_aum_floor` | fact_portfolio_snapshot | 420 | AUM is exactly $1,000.00, a source-system minimum. The value is internally consistent but the true balance may be lower (D19) |
| `flag_aum_floor` | fact_fees | 386 | Fee computed on the $1,000 floor basis (D19) |
| `flag_non_trading_day` | fact_transactions | 40,630 | Buy or Sell dated on a weekend; probably a booking date, not the trade date (D14) |
| `flag_after_last_snapshot` | fact_transactions | 2,410 | Transaction for an inactive client after their final monthly snapshot (D15) |

## Values changed (summary)

| Table.column | Cells | Change |
|---|---:|---|
| dim_client.state | 77 | full name → USPS code (D02) |
| dim_client.risk_profile | 75 | blank → `Unknown` (D03); **not** a sixth risk level |
| fact_transactions.security_id | 197,044 | `45.0` → `45` (D10) |
| fact_transactions.shares | 835 | negative Buy → absolute value; verified against `amount` (D12) |
| fact_portfolio_snapshot.return_ytd | 300 + 135 | `9.28%` → `0.0928` (D17); scientific → plain decimal (D18) |
| fact_portfolio_snapshot.active_alpha_ytd | 756 | scientific → plain decimal (D18) |

## Known limitations (not fixed, on purpose)

1. **Advisory Fee transactions ≠ fact_fees.** 0 of 30,679 client-months match (median ratio 3.11). Use `fact_fees` for revenue, and never add the two together. *Reason:* they describe different charges, and no key links them (D16).
2. **7,350 snapshot months have no fee row.** *Reason:* waivers are plausible, and a fee cannot be invented (D22).
3. **Dividend amount = shares × price**, the size of a trade rather than a yield payment, and one security's price ranges from about $10 to $500 over the period. *Reason:* there is no dividend rate or price history to check against. Treat dividend totals as unverified (D25).
4. **is_trading_day = Monday–Friday.** 9 fixed-date market holidays are counted as trading days. *Reason:* no exchange holiday calendar is in the source (D08).
5. **75 clients have risk_profile = Unknown.** *Reason:* their benchmark (60/40) hints at "Balanced", but a suitability profile must not be guessed (D03).
6. **Extreme YTD returns** (498 rows < −90%, 977 > +100%) come from tiny accounts near the $1,000 floor. *Reason:* they are internally consistent, so use AUM-weighted returns rather than simple averages (D20).
7. **client_tier is the onboarding tier.** 647 clients would be a different tier on current AUM. *Reason:* by definition (D23).
8. **dim_advisor.aum_target_mm** is far below actual books (median ratio 4.52). *Reason:* the target's definition is unknown (D26).
9. **200 orphan transactions ($10.9 M)** are excluded and held in `data/audit/quarantine_fact_transactions_orphans.csv`. They can be re-loaded if the client master is updated (D13).

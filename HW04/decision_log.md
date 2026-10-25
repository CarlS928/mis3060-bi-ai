# HW4 Decision Log: Wildcat Capital data cleaning

I wrote this log **before** any cleaning code. Each entry is the specification for one transformation in `scripts/02_clean.py` (or the reason there is no transformation). All evidence comes from `reports/dq_summary_raw.csv`, produced by `scripts/01_profile.py` on the raw files.

**Decision vocabulary:** convert · standardize · fill · flag · quarantine · **leave as is**.
**Rule of the log:** a value is repaired only when another column or table confirms the repair. Otherwise it is flagged or left as is. No value is invented.

## Order of operations (and why)

1. **Dimensions first** (D01–D03). Fact-table RI is measured against dimension keys, so `dim_client` has to be de-duplicated before any orphan check means anything.
2. **Key formats before RI** (D10). If `'45.0'` is not normalised to `'45'` first, 197,175 valid security keys look like orphans and would be quarantined by mistake.
3. **Quarantine true orphans** (D13). This runs only after keys are in their final format.
4. **Value repairs that can be reconciled** (D12, D17, D18). Each one is checked against a recomputation before it is applied, and asserted after.
5. **Flags last** (D14, D15, D19). Flags describe the final rows, so quarantined rows never carry a flag.

## Summary

| # | Table.column | Decision | Rows |
|---|---|---|---:|
| D01 | dim_client (whole row) | quarantine | 25 |
| D02 | dim_client.state | standardize | 78 raw → 77 after D01 |
| D03 | dim_client.risk_profile | fill "Unknown" | 75 |
| D04 | dim_client.zip_code | leave as is | 232 |
| D05 | dim_advisor.certifications | leave as is | 6 |
| D06 | dim_security.sector / expense_ratio_bps | leave as is | 219 / 281 |
| D07 | dim_security.name | leave as is | 6 |
| D08 | dim_date.is_trading_day | leave as is | 9 |
| D09 | dim_benchmark.benchmark_id = 6 | leave as is | 1 |
| D10 | fact_transactions.security_id | convert | 197,175 |
| D11 | fact_transactions.security_id / shares / price blanks | leave as is | 101,597 |
| D12 | fact_transactions.shares | convert (sign) | 836 raw → 835 after D13 |
| D13 | fact_transactions.client_id | quarantine | 200 |
| D14 | fact_transactions.txn_date (Buy/Sell on weekends) | flag | 40,649 raw → 40,630 after D13 |
| D15 | fact_transactions.txn_date (after last snapshot) | flag | 2,410 |
| D16 | fact_transactions Advisory Fee vs fact_fees | leave as is | 35,766 |
| D17 | fact_portfolio_snapshot.return_ytd (percent strings) | convert | 300 |
| D18 | fact_portfolio_snapshot.return_ytd / active_alpha_ytd (scientific notation) | standardize | 135 / 756 |
| D19 | fact_portfolio_snapshot.aum, fact_fees.aum_basis = 1000.0 | flag | 420 / 386 |
| D20 | fact_portfolio_snapshot.return_ytd extremes | leave as is | 498 / 977 |
| D21 | fact_portfolio_snapshot.return_ytd = 0.0 | leave as is | 68 |
| D22 | fact_portfolio_snapshot months with no fee | leave as is | 7,350 |
| D23 | dim_client.client_tier vs current AUM | leave as is | 647 |
| D24 | Boolean encodings across tables | leave as is | n/a |
| D25 | fact_transactions Dividend amount / price per security | leave as is | 53,864 |
| D26 | dim_advisor.aum_target_mm vs actual book | leave as is | 25 |

---

## D01: dim_client near-duplicate clients

| Field | Entry |
|---|---|
| **Table / column** | `dim_client` (whole row), client_id 2501–2525 |
| **Evidence** | 25 rows share every attribute (first name, age, city, state, zip, initial_aum, client_since, advisor, tier, account type, risk, is_active) with a lower-numbered client. Only `last_name` differs, by one trailing character: 23 drop a letter (674 Taylor / 2501 Taylo, 1703 Lopez / 2511 Lope), 2 add one (889 Pace / 2515 Pacen, 1193 Lee / 2512 Leen). `initial_aum` has 2,500 distinct values on 2,525 rows. In group 3, all 25 higher IDs are "never referenced by any table": 0 fee, snapshot or transaction rows point to them. |
| **Dimension violated** | Uniqueness, Accuracy |
| **Decision** | **Quarantine** the 25 higher-ID copies to `quarantine_dim_client_duplicates.csv`, adding the surviving `client_id` as `duplicate_of`. |
| **Justification** | One person counted twice inflates client counts and per-advisor headcount by 1%. The surviving row is the one every fact table already uses, so dropping the copy loses no activity. The 1-character name edits look like an entry or OCR defect, not a second person: two people would not share an identical age, zip and AUM to the cent. |
| **Verification** | Before quarantine, assert that 0 fact rows reference the 25 IDs and that each pair matches on every non-name column. After, assert that the natural key is unique. |
| **Risk** | If any pair were really two people, we under-count one client. The risk is low because the copies have zero activity. |

## D02: dim_client.state full names

| Field | Entry |
|---|---|
| **Table / column** | `dim_client.state` |
| **Evidence** | 78 rows (3.1%) fail the 2-letter allowed list: Pennsylvania 25, Florida 15, New York 14, New Jersey 13, California 5, Illinois 4, Texas 2. The other 2,447 rows use USPS codes. |
| **Dimension violated** | Consistency, Validity |
| **Decision** | **Standardize** to the USPS code with an explicit 7-entry map. |
| **Justification** | Otherwise a state slicer shows "PA" and "Pennsylvania" as two regions and under-reports PA (the largest state) by 25 clients. The mapping is 1:1 and unambiguous. |
| **Verification** | Assert that every mapped value is in the allowed list and that the post-map PA count = 414 + 25. |
| **Risk** | None meaningful; the map is deterministic. |

## D03: dim_client.risk_profile blanks

| Field | Entry |
|---|---|
| **Table / column** | `dim_client.risk_profile` |
| **Evidence** | 76 blanks in raw. One belongs to a D01 duplicate, so 75 remain after de-duplication. In group 4, every snapshot of those 75 clients (3,942 rows) uses benchmark 3 (60/40 Blend). That is the benchmark the 762 "Balanced" clients use. |
| **Dimension violated** | Completeness |
| **Decision** | **Fill with the literal "Unknown".** Do **not** infer "Balanced". |
| **Justification** | Benchmark 3 is consistent with "Balanced", but it is also the natural system default when no profile is on file. Writing "Balanced" would turn a suitability gap (a compliance issue) into a fact we cannot prove. "Unknown" keeps these clients visible in a BI slicer instead of hiding them as (Blank), and tells the committee 75 suitability questionnaires are missing. |
| **Verification** | Assert 0 blanks after, exactly 75 "Unknown", and that no other category count changed. |
| **Risk** | Analysts must not treat "Unknown" as a sixth risk level. This is documented in README_clean. |

## D04: dim_client.zip_code leading zeros (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_client.zip_code` |
| **Evidence** | 232 zip codes (9.2%) start with 0 (e.g. 03897). All 2,525 are 5 digits. |
| **Dimension violated** | None. This is a legitimate structure. |
| **Decision** | **Leave as is.** Keep it as text and set the BI type to Text. |
| **Justification** | A numeric parse turns 03897 into 3897, which is an invalid zip for NH/MA/NJ clients. Zip codes are identifiers, not numbers. |
| **Risk** | A BI tool auto-detecting the type will strip the zeros. README_clean says to set it to Text. |

## D05: dim_advisor.certifications = "None" (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_advisor.certifications` |
| **Evidence** | 6 of 25 advisors have the literal string "None". Default `read_csv` would turn it into NaN. |
| **Dimension violated** | None. This is a legitimate category ("holds no certification"). |
| **Decision** | **Leave as is.** |
| **Justification** | The value means "no certification", which is a real answer, not missing data. Turning it into a blank would make the advisor look un-surveyed. |
| **Risk** | Tools that read "None" as null. README_clean warns about this. |

## D06: dim_security.sector / expense_ratio_bps blanks (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_security.sector` (219 blank), `dim_security.expense_ratio_bps` (281 blank) |
| **Evidence** | Group 2 null-pattern rule: all 219 blank sectors are ETFs and all 281 blank expense ratios are individual stocks, with 0 exceptions. |
| **Dimension violated** | None. This is a legitimate structure. |
| **Decision** | **Leave as is.** |
| **Justification** | An ETF has no single sector and a stock has no expense ratio. Filling either would invent data, and a filled 0 bps would understate fund costs. |
| **Risk** | An average expense ratio must be computed over ETFs only. Documented. |

## D07: dim_security duplicate names (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_security.name` |
| **Evidence** | 3 names appear twice (Jones Inc Fund, Davis PLC Fund, Graham Group Inc.). Each pair has different tickers, benchmarks and expense ratios. Tickers are 100% unique. |
| **Dimension violated** | None. These are different securities. |
| **Decision** | **Leave as is.** |
| **Justification** | Ticker is the business key, and the pairs differ on attributes. Merging them would combine two holdings. |
| **Risk** | A report grouped by name merges them, so group by ticker. |

## D08: dim_date.is_trading_day includes market holidays (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_date.is_trading_day` |
| **Evidence** | The flag equals Mon–Fri on all 1,827 rows (0 mismatches). It marks 9 weekday market holidays (e.g. 2020-01-01, 2020-12-25) as trading days. Every other derived column (year, quarter, month, names, ISO week, period-end flags) matches the date on 100% of rows, and the calendar has no gaps from 2020-01-01 to 2024-12-31. |
| **Dimension violated** | Accuracy (minor) |
| **Decision** | **Leave as is.** Document it as a limitation. |
| **Justification** | Correcting the flag needs an authoritative NYSE holiday calendar, which is not in our eight files. Only 3 fixed-date holidays are detectable here; a partial fix would be worse than a documented weekday definition. |
| **Risk** | Trading-day counts overstate by about 9 per 5 years plus floating holidays. |

## D09: dim_benchmark id 6 never used (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_benchmark.benchmark_id = 6` (MSCI Emerging Markets) |
| **Evidence** | Not referenced by `dim_security` or `fact_portfolio_snapshot`. |
| **Dimension violated** | None |
| **Decision** | **Leave as is.** |
| **Justification** | A dimension may hold members with no facts yet. Deleting it would break a future emerging-markets fund. |
| **Risk** | None. |

## D10: fact_transactions.security_id stored as float text

| Field | Entry |
|---|---|
| **Table / column** | `fact_transactions.security_id` |
| **Evidence** | All 197,175 non-blank values look like `45.0`. A text-exact join to `dim_security.security_id` (`45`) fails on 100% of them. After `'45.0'→'45'` there are 0 orphans. |
| **Dimension violated** | Validity, Referential Integrity |
| **Decision** | **Convert** to integer text (strip `.0`). |
| **Justification** | The IDs are integers that an upstream system wrote through a float column (the blanks forced float). Without the fix, the security dimension does not join in Power BI or a text merge. |
| **Verification** | Before: assert every value matches `^\d+\.0$` (no real fractions are lost). After: assert 100% of non-blank keys exist in `dim_security`. |
| **Risk** | None. The numeric value is identical. |

## D11: fact_transactions structural blanks (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `fact_transactions.security_id`, `shares`, `price` |
| **Evidence** | 101,597 blanks in each column, 0 exceptions to the rule "blank exactly when txn_type ∈ {Deposit 35,981, Withdrawal 29,850, Advisory Fee 35,766}". |
| **Dimension violated** | None. This is a legitimate structure. |
| **Decision** | **Leave as is.** |
| **Justification** | A cash deposit has no security, shares or price. A filled 0 would drag down an average-price measure. |
| **Risk** | The security relationship in Power BI must allow blanks (many-to-one, not enforced). |

## D12: fact_transactions negative shares on Buys

| Field | Entry |
|---|---|
| **Table / column** | `fact_transactions.shares` |
| **Evidence** | 836 rows (0.28%) have shares < 0, all with txn_type = Buy. For all 836, `|shares| × price = amount` within $0.005. Amount is positive on every row in the table, and every other Buy has positive shares. |
| **Dimension violated** | Validity (sign rule), Consistency |
| **Decision** | **Convert** shares to the absolute value. |
| **Justification** | Direction is carried by txn_type, and amount and price are positive. The reconciliation proves the magnitude is right, so only the sign is wrong. Left alone, net-shares-held and position calculations would be off by 2× each bad row. |
| **Verification** | Before: assert that the reconciliation holds on all 836. After: assert 0 negative shares and `|shares × price − amount| ≤ 0.01` on every trade row. |
| **Risk** | If some were really Sells mislabelled as Buys, flipping the sign keeps the wrong direction. Rejected because txn_type and the positive amount agree. |

## D13: fact_transactions orphan client_id

| Field | Entry |
|---|---|
| **Table / column** | `fact_transactions.client_id` |
| **Evidence** | 200 rows (0.07%), each with a different client_id from 2702 to 3192. None exist in `dim_client`, `fact_fees` or `fact_portfolio_snapshot`. Their advisor_ids and security_ids are valid. Total amount: $10,888,495.37 of $16.16 B (0.07%). Mix: 58 Buy, 38 Dividend, 35 Sell, 25 Deposit, 24 Advisory Fee, 20 Withdrawal. |
| **Dimension violated** | Referential Integrity |
| **Decision** | **Quarantine** to `quarantine_fact_transactions_orphans.csv` (all original columns plus a reason). |
| **Justification** | No other column or table identifies the client, so any remap would be a guess. Kept in the fact table, they appear as a "(Blank)" client in every client report. |
| **Verification** | Assert raw rows = clean rows + quarantined rows, and 100% client match after. |
| **Risk** | Advisor-level totals drop by $10.9 M. If the client master is just late, these rows can be re-loaded from quarantine. |

## D14: Buy/Sell dated on weekends

| Field | Entry |
|---|---|
| **Table / column** | `fact_transactions.txn_date` |
| **Evidence** | 40,649 Buy/Sell rows (28.4% of trades) fall on days with `is_trading_day = 0`. |
| **Dimension violated** | Accuracy/Plausibility |
| **Decision** | **Flag** with `flag_non_trading_day` (0/1). |
| **Justification** | Exchanges do not settle on Saturday/Sunday, so these dates are probably entry or booking dates, not trade dates. The true trade date is not recoverable from any table, and moving it to Friday or Monday would invent data. |
| **Risk** | Daily trading-volume charts show weekend volume. Analysts can filter on the flag. |

## D15: Transactions after an inactive client's last snapshot

| Field | Entry |
|---|---|
| **Table / column** | `fact_transactions.txn_date` vs `fact_portfolio_snapshot` / `dim_client.is_active` |
| **Evidence** | 2,410 rows (131 inactive clients) are dated after the client's final monthly snapshot. Separately, is_active agrees with snapshot coverage for all 2,500 clients. |
| **Dimension violated** | Consistency (cross-table) |
| **Decision** | **Flag** with `flag_after_last_snapshot`. |
| **Justification** | Either the account was closed and activity kept posting (an ops issue), or the snapshot feed stopped early. We cannot tell which, but the rows are real activity with valid keys. |
| **Risk** | Small overstatement of post-closure flows if they are booking errors. |

## D16: Advisory Fee transactions do not reconcile to fact_fees (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `fact_transactions` (txn_type = Advisory Fee) vs `fact_fees.amount` |
| **Evidence** | 0 of 30,679 client-months match. The median ratio of txn fee to fee table is 3.11, and 5,087 client-months have more than one Advisory Fee debit. In contrast, `fact_fees.amount` recomputes exactly from `aum_basis × bps / 10000 / 12` on 100% of rows, and `aum_basis` equals the snapshot AUM for the same client-month on 100% of rows. |
| **Dimension violated** | Consistency (two systems, two fee concepts) |
| **Decision** | **Leave as is.** Document it. |
| **Justification** | The fee table is internally proven, while the transaction debits are a different measure (cash debited, possibly quarterly or including other charges). Adjusting either one to match the other would be invention. |
| **Risk** | Revenue reports must pick one source. README_clean recommends `fact_fees` and warns never to add the two together. |

## D17: return_ytd stored as percent strings

| Field | Entry |
|---|---|
| **Table / column** | `fact_portfolio_snapshot.return_ytd` |
| **Evidence** | 300 rows (0.23%) look like `9.28%` (188 positive, 112 negative), so numeric parsing fails. With value/100, `return_ytd − benchmark_return_ytd = active_alpha_ytd` holds within 0.00005 on all 300. 233 differ only by the 2-decimal rounding of the percent string. |
| **Dimension violated** | Validity, Consistency |
| **Decision** | **Convert** to decimal (`9.28%` → `0.0928`). |
| **Justification** | Read as 9.28, the YTD return would be 100× too large and wreck every average. The alpha identity confirms /100 is the right scale. |
| **Verification** | Assert 0 percent strings remain and the alpha residual is ≤ 0.00005 on the converted rows. |
| **Risk** | The 2-decimal source loses precision (≤0.5 bp). It is not recoverable, and I accept it. |

## D18: Scientific notation in return columns

| Field | Entry |
|---|---|
| **Table / column** | `fact_portfolio_snapshot.return_ytd` (135), `active_alpha_ytd` (756) |
| **Evidence** | Values like `9.9e-05` sit among plain decimals. They parse, but the format differs. |
| **Dimension violated** | Consistency |
| **Decision** | **Standardize** to plain decimal text (`0.000099`). |
| **Justification** | Some BI and Excel imports treat `e-05` strings as text. A single format avoids that. |
| **Verification** | Assert that the float value is unchanged on every row. |
| **Risk** | None. The values are numerically identical. |

## D19: AUM floor of exactly $1,000

| Field | Entry |
|---|---|
| **Table / column** | `fact_portfolio_snapshot.aum` (420 rows), `fact_fees.aum_basis` (386 rows) |
| **Evidence** | `1000.0` is the only exact value repeated 20+ times in a column with 129,062 distinct values. The fee amount on those rows (0.65–0.80) equals `1000 × bps / 120000` exactly. Return YTD on those months has a median of −94%, and the next month moves off the floor (e.g. client 29: 1000.00 → 1013.46). |
| **Dimension violated** | Accuracy/Plausibility (possible system floor) |
| **Decision** | **Flag** with `flag_aum_floor` in both tables; values unchanged. |
| **Justification** | The value agrees with three other columns, so it is not a random placeholder: it behaves like a minimum-balance floor in the source system. The true balance (could be $0–$1,000) is unknown, so we must not overwrite it. |
| **Risk** | Floored months slightly overstate AUM and fees, by at most $1,000 per row. |

## D20: Extreme YTD returns (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `fact_portfolio_snapshot.return_ytd` |
| **Evidence** | 498 rows below −90% and 977 above +100% (max 94.67). All satisfy the alpha identity, are concentrated in small accounts (78% have AUM under $100k; median $40k vs $485k overall), and none is below the natural bound of −100%. |
| **Dimension violated** | Accuracy/Plausibility (to investigate) |
| **Decision** | **Leave as is.** They get IQR outlier flags in validation. |
| **Justification** | Percentage returns on a tiny base are mathematically extreme but internally consistent. "Unusual" is not "wrong". |
| **Risk** | Simple averages of return_ytd are distorted. Use AUM-weighted returns. Documented. |

## D21: return_ytd exactly 0.0 (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `fact_portfolio_snapshot.return_ytd` |
| **Evidence** | 68 rows. Alpha = −benchmark on each, so the row is internally consistent. Spread over all 12 months. |
| **Dimension violated** | None proven |
| **Decision** | **Leave as is.** |
| **Justification** | A flat month for a cash-heavy account is possible, and the identity holds. |
| **Risk** | If 0.0 is a default for "not computed", 68 rows (0.05%) understate return. |

## D22: Snapshot months with no fee (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `fact_portfolio_snapshot` vs `fact_fees` |
| **Evidence** | 7,350 client-months (5.7%, 2,261 clients) have a snapshot but no fee. The reverse is 0: every fee has a snapshot. |
| **Dimension violated** | Completeness (possible) |
| **Decision** | **Leave as is.** |
| **Justification** | Fee waivers or billing holidays are normal in wealth management, and a missing fee cannot be invented. |
| **Risk** | If they are true billing misses, revenue is understated. That is an operational follow-up, not a cleaning step. |

## D23: client_tier vs current AUM (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_client.client_tier` |
| **Evidence** | Tier matches the `initial_aum` band (<$500k Retail, $500k–$5M HNW, ≥$5M UHNW) on 100% of rows. It differs from the tier implied by the latest snapshot AUM for 647 clients. |
| **Dimension violated** | None. Tier is an onboarding attribute. |
| **Decision** | **Leave as is.** |
| **Justification** | The table defines tier by initial AUM, so drift is market movement, not an error. |
| **Risk** | Analysts wanting a current tier must derive it from snapshots. |

## D24: Mixed Boolean encodings (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_client.is_active`, `dim_security.is_etf` (True/False) vs `dim_date.is_*` (0/1) |
| **Evidence** | Both encodings are 100% valid within their own column. |
| **Dimension violated** | Consistency (cross-table style only) |
| **Decision** | **Leave as is.** README_clean gives the BI type for each. |
| **Justification** | "Same columns" is a requirement. Both forms load as Boolean in Power BI with an explicit type, so rewriting about 3,000 values adds risk with no analytic gain. |
| **Risk** | None if the type settings are applied. |

## D25: Dividend amounts and per-security prices (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `fact_transactions` (Dividend), `price` |
| **Evidence** | Dividend amount = shares × price exactly (like a trade value), e.g. $67,311 on 455 shares. Prices for one security range from about $10 to $500 across the period (e.g. security 1: 10.15–499.70). |
| **Dimension violated** | Accuracy/Plausibility (business meaning unclear) |
| **Decision** | **Leave as is.** Document it as a known limitation. |
| **Justification** | No table holds a dividend rate or a price history to check against. The rows are internally consistent, so changing them is not possible without inventing data. |
| **Risk** | Summing Dividend amounts as "income" likely overstates income. Flagged to the committee. |

## D26: Advisor book vs aum_target_mm (leave as is)

| Field | Entry |
|---|---|
| **Table / column** | `dim_advisor.aum_target_mm` |
| **Evidence** | All 25 advisors' Dec-2024 books exceed their target. The median book/target ratio is 4.52. |
| **Dimension violated** | None proven (unit or definition unknown) |
| **Decision** | **Leave as is.** |
| **Justification** | The target may be new-money, annual, or in different units. No table defines it. |
| **Risk** | Do not chart "% of target" until the definition is confirmed. |

---

## Post-run note (added after running 02_clean.py)

The audit counts above are on raw data. Because quarantines run first, three repair counts in `data/audit/cleaning_log.csv` are smaller than the audit evidence. I checked each one and none is a discrepancy:

- **D02:** 77 states changed, not 78. Client 2517 (a D01 duplicate of 739) carried "Florida" and was quarantined first.
- **D12:** 835 shares changed, not 836. One negative-share Buy belonged to an orphan client and was quarantined in D13.
- **D14:** 40,630 weekend trades flagged, not 40,649. 19 weekend trades were orphan rows.

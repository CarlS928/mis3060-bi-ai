# HW5: Wildcat Capital Star Schema Design

MIS3060 Business Intelligence with AI · Carl Soderman

## Part A — Keys

| Table | Type | Primary key | Foreign keys (column → table[column]) |
|---|---|---|---|
| dim_advisor | Dimension | `advisor_id` | — |
| dim_benchmark | Dimension | `benchmark_id` | — |
| dim_client | Dimension | `client_id` | `advisor_id` → dim_advisor[advisor_id] |
| dim_date | Dimension | `date_id` | — |
| dim_security | Dimension | `security_id` | `benchmark_id` → dim_benchmark[benchmark_id] |
| fact_fees | Fact | `fee_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`fee_date` → dim_date[date] |
| fact_portfolio_snapshot | Fact | `snapshot_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`benchmark_id` → dim_benchmark[benchmark_id]<br>`snapshot_date` → dim_date[date] |
| fact_transactions | Fact | `txn_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`security_id` → dim_security[security_id] *(blank on cash rows)*<br>`txn_date` → dim_date[date] |

**13 foreign keys** in total: two in dimension tables (`dim_client → dim_advisor`, `dim_security → dim_benchmark`) and eleven in the three fact tables.

### Notes

- **Fact dates join to `dim_date[date]`, not `dim_date[date_id]`.** The facts store calendar dates (`2020-01-01`); `date_id` is a sequence number 1–1,827. In [reports/date_join.csv](reports/date_join.csv), 100% of `fee_date`, `snapshot_date` and `txn_date` values match `dim_date[date]` and 0% match `date_id`.
- **`fact_transactions[security_id]` can legitimately be blank.** 101,528 of 298,572 rows (34%) have no security, and they are exactly the cash rows: Deposit 35,956, Advisory Fee 35,742, Withdrawal 29,830. Money moving in or out of an account, or a fee debit, has no security behind it. Every Buy, Sell and Dividend row has a `security_id`, and all 197,044 non-blank values match `dim_security`. This is expected structure, not an orphan. No other foreign key has any blanks.
- **`dim_client[client_since]` is not a foreign key.** It is a date, but it runs from 2015-01-01 to 2022-12-30 and 1,532 of the 2,500 clients joined before `dim_date` starts (2020-01-01). It is a descriptive attribute of the client, not a link to the calendar.
- **`advisor_id` appears four times** (on `dim_client` and on all three facts). On every fact row it agrees with the client's advisor in `dim_client` (100% on all three tables), so the direct fact → advisor key and the fact → client → advisor path give the same answer. Which one to keep active is Part E (b).
- **`benchmark_id` appears twice** (on `dim_security` and on `fact_portfolio_snapshot`). On the snapshot it is the benchmark the account is measured against; on the security it is the benchmark for that holding's asset class. They mean different things, so both are listed.

### Proof in code

[scripts/01_keys.py](scripts/01_keys.py) loads every key as text (so a key is compared exactly as stored, the way a relationship sees it) and stops on an `AssertionError` if any check fails.

```bash
python scripts/01_keys.py      # run from HW05/, ~5 s
```

**Primary keys** ([reports/pk_checks.csv](reports/pk_checks.csv)): rows = distinct values, no blanks, on all eight tables.

| Table | Primary key | Rows | Distinct | Blanks | Unique |
|---|---|---:|---:|---:|:---:|
| dim_advisor | `advisor_id` | 25 | 25 | 0 | ✓ |
| dim_benchmark | `benchmark_id` | 8 | 8 | 0 | ✓ |
| dim_client | `client_id` | 2,500 | 2,500 | 0 | ✓ |
| dim_date | `date_id` | 1,827 | 1,827 | 0 | ✓ |
| dim_security | `security_id` | 500 | 500 | 0 | ✓ |
| fact_fees | `fee_id` | 122,197 | 122,197 | 0 | ✓ |
| fact_portfolio_snapshot | `snapshot_id` | 129,547 | 129,547 | 0 | ✓ |
| fact_transactions | `txn_id` | 298,572 | 298,572 | 0 | ✓ |

Row counts match the handout for all eight tables. `dim_date[date]` is also unique (1,827 dates for 1,827 rows), which is required for it to be the one side of the date relationships.

**Foreign keys** ([reports/fk_checks.csv](reports/fk_checks.csv)): 13 of 13 at a 100% match rate, 0 orphans.

| Foreign key | References | Rows | Blank | Matched | Orphans |
|---|---|---:|---:|---:|---:|
| dim_client[advisor_id] | dim_advisor[advisor_id] | 2,500 | 0 | 2,500 | 0 |
| dim_security[benchmark_id] | dim_benchmark[benchmark_id] | 500 | 0 | 500 | 0 |
| fact_fees[client_id] | dim_client[client_id] | 122,197 | 0 | 122,197 | 0 |
| fact_fees[advisor_id] | dim_advisor[advisor_id] | 122,197 | 0 | 122,197 | 0 |
| fact_fees[fee_date] | dim_date[date] | 122,197 | 0 | 122,197 | 0 |
| fact_portfolio_snapshot[client_id] | dim_client[client_id] | 129,547 | 0 | 129,547 | 0 |
| fact_portfolio_snapshot[advisor_id] | dim_advisor[advisor_id] | 129,547 | 0 | 129,547 | 0 |
| fact_portfolio_snapshot[benchmark_id] | dim_benchmark[benchmark_id] | 129,547 | 0 | 129,547 | 0 |
| fact_portfolio_snapshot[snapshot_date] | dim_date[date] | 129,547 | 0 | 129,547 | 0 |
| fact_transactions[client_id] | dim_client[client_id] | 298,572 | 0 | 298,572 | 0 |
| fact_transactions[advisor_id] | dim_advisor[advisor_id] | 298,572 | 0 | 298,572 | 0 |
| fact_transactions[security_id] | dim_security[security_id] | 298,572 | 101,528 | 197,044 | 0 |
| fact_transactions[txn_date] | dim_date[date] | 298,572 | 0 | 298,572 | 0 |

## Part B — Grain

| Fact table | Grain |
|---|---|
| fact_fees | One row represents the single fee charged to one client for one calendar month, dated the first of that month. |
| fact_portfolio_snapshot | One row represents the month-start position of one client's account: its AUM, year-to-date return and cash share as of the first of that month. |
| fact_transactions | One row represents one individual transaction in a client's account on one day: a trade (Buy, Sell), dividend, cash movement (Deposit, Withdrawal) or advisory fee debit. |

### Notes

- **fact_fees: client × month.** `client_id + fee_date` is unique on all 122,197 rows, and every `fee_date` is the 1st of a month (2020-01 to 2024-12). `fee_type` is an attribute of the row, not part of the grain: a client is charged at most one fee per month (1 type per client-month), although the type can change from month to month (up to 4 types per client over the five years). There are 7,350 client-months with a snapshot but no fee, so fees are sparser than snapshots: not every account is billed every month.
- **fact_portfolio_snapshot: client × month.** `client_id + snapshot_date` is unique on all 129,547 rows, and every `snapshot_date` is the 1st of a month. Each client has one account: `account_type` never changes for a client and equals `dim_client[primary_account_type]` on 100% of rows, so "client" and "account" are the same level here. `year` and `month` repeat the snapshot date and give the same grain.
- **fact_transactions: one transaction.** No combination of business columns identifies a row. `client_id + txn_date` repeats on 12,804 rows, adding `txn_type` still leaves 2,503 repeats, and adding `security_id` still leaves 622 (e.g. client 1 made two Deposits on 2024-09-25, of $94,893.52 and $26,587.27). These are separate events, not duplicates: no two rows are identical apart from `txn_id`. The grain is therefore the transaction itself, and `txn_id` is the only key that identifies it.

### Proof in code

[scripts/02_grain.py](scripts/02_grain.py) tests each declared grain and the alternatives above, writes [reports/grain_checks.csv](reports/grain_checks.csv), and stops on an `AssertionError` if a declared grain is not unique.

```bash
python scripts/02_grain.py     # run from HW05/, ~5 s
```

| Fact table | Columns tested | Declared grain | Rows | Distinct | Repeats |
|---|---|:---:|---:|---:|---:|
| fact_fees | `client_id` + `fee_date` | ✓ | 122,197 | 122,197 | 0 |
| fact_portfolio_snapshot | `client_id` + `snapshot_date` | ✓ | 129,547 | 129,547 | 0 |
| fact_transactions | `txn_id` | ✓ | 298,572 | 298,572 | 0 |
| fact_transactions | `client_id` + `txn_date` | | 298,572 | 285,768 | 12,804 |
| fact_transactions | `client_id` + `txn_date` + `txn_type` | | 298,572 | 296,069 | 2,503 |
| fact_transactions | `client_id` + `txn_date` + `txn_type` + `security_id` | | 298,572 | 297,950 | 622 |

## Part C — Measures

Every numeric column in the three fact tables. For each one, I asked: *if I add this up across clients, across months, and across both, what does the total mean?* The numbers in the Evidence column come from [scripts/03_measures.py](scripts/03_measures.py) ([reports/measure_checks.csv](reports/measure_checks.csv)).

### Fact measures

| Table | Column | Type | How it may be summed or averaged | Evidence |
|---|---|---|---|---|
| fact_fees | `amount` | **Additive** | Fee dollars can be summed across clients, advisors, fee types and months, and the total is revenue for that slice. | `amount` = `aum_basis` × `bps_charged` / 10,000 / 12 on 100% of rows. Summing by month or by client gives the same $204,675,583.12. |
| fact_fees | `aum_basis` | **Semi-additive** | A balance: sum it across clients for one month, but never across months. Over time, average the monthly totals or take the last month. | `aum_basis` equals the snapshot `aum` for the same client-month on 100% of rows. Summed over 2024 it gives $128.4 bn, about 10× the firm's real AUM. |
| fact_fees | `bps_charged` | **Non-additive** | An annual fee rate. Summing it means nothing, and a simple average is misleading: the firm-wide rate must be weighted by AUM, i.e. SUM(`amount`) × 12 × 10,000 / SUM(`aum_basis`). | Simple average 75.99 bps vs AUM-weighted 45.61 bps: large accounts pay lower rates. |
| fact_portfolio_snapshot | `aum` | **Semi-additive** | Assets under management at a point in time: additive across clients, advisors and benchmarks for one month, not across months. For a period, use the closing (last) month or the average of monthly totals. | Firm AUM on 2024-12-01 is $12.73 bn. SUM over all 60 months is $566.7 bn, 45× too large. |
| fact_portfolio_snapshot | `return_ytd` | **Non-additive** | A cumulative percentage return that resets every January. It cannot be summed across clients or months. Across clients, weight by `aum`. Across months, take the latest month in the year; never sum or average the monthly values. | 2024-12-01: simple average 33.49%, AUM-weighted 20.00%, SUM 77,866%. Client 1's twelve 2024 values sum to 123.41%, but their actual YTD return is 23.60%. Values drop back each January (client 1: 22.98% in Dec 2020, 2.40% in Jan 2021). |
| fact_portfolio_snapshot | `benchmark_return_ytd` | **Non-additive** | The benchmark's cumulative YTD return, repeated on every client row for that benchmark and month. Summing over clients multiplies one index return by the number of clients. Read one value per benchmark-month, or weight it by `aum` to get a blended benchmark. | Exactly 1 distinct value per `benchmark_id` + `snapshot_date`. |
| fact_portfolio_snapshot | `active_alpha_ytd` | **Non-additive** | A difference of two percentages (`return_ytd` − `benchmark_return_ytd`). It follows the same rules as `return_ytd`: no sums, AUM-weighted across clients, latest month across time. | Reconciles to `return_ytd` − `benchmark_return_ytd` on 100% of rows. |
| fact_portfolio_snapshot | `cash_pct` | **Non-additive** | The share of an account held in cash. Summing percentages gives nothing meaningful. Firm cash share = SUM(`aum` × `cash_pct`) / SUM(`aum`) for one month. | 2024-12-01: simple 4.42% vs AUM-weighted 4.41%. The values happen to be close here, but only the weighted figure is correct by construction. |
| fact_transactions | `amount` | **Additive** (within `txn_type`) | Dollar value of a transaction, summable across clients, securities and dates. Every amount is positive and the direction comes from `txn_type`, so it must always be split or filtered by type: summing all types together adds inflows to outflows. Net new money = SUM(Deposit) − SUM(Withdrawal). | 0 rows with `amount` ≤ 0. Net new money is $327.4 m; SUM over all types is $16.1 bn, which mixes trades, flows and fees. |
| fact_transactions | `shares` | **Semi-additive** | Additive across clients and dates **for one security** (net shares traded = Buy − Sell), but not across securities: 100 shares of one stock plus 100 of another is not a quantity of anything. Blank on cash rows. | `amount` = `shares` × `price` on 100% of Buy/Sell/Dividend rows. 0 rows with `shares` ≤ 0, so Sells are positive too. |
| fact_transactions | `price` | **Non-additive** | A per-share price at the time of the trade. It is never summed. Average price = SUM(`amount`) / SUM(`shares`) (share-weighted), for one security and one `txn_type`. Blank on cash rows. | Buy rows: simple average $255.10 vs share-weighted $255.28. |

**Summary:** 2 additive (`fact_fees[amount]`, `fact_transactions[amount]`), 3 semi-additive (`aum_basis`, `aum`, `shares`) and 6 non-additive (`bps_charged`, `return_ytd`, `benchmark_return_ytd`, `active_alpha_ytd`, `cash_pct`, `price`). AUM and AUM basis are the classic semi-additive measures: they can be summed across clients but not across time. `shares` is semi-additive across a different dimension, security.

### Numeric columns in the facts that are not measures

| Table | Column | What it is | Why it is not summed |
|---|---|---|---|
| fact_fees | `fee_id` | Primary key | An identifier; count it, don't sum it |
| fact_fees | `client_id`, `advisor_id` | Foreign keys | Identifiers; the sum of IDs is meaningless |
| fact_portfolio_snapshot | `snapshot_id` | Primary key | Identifier |
| fact_portfolio_snapshot | `client_id`, `advisor_id`, `benchmark_id` | Foreign keys | Identifiers |
| fact_portfolio_snapshot | `year`, `month` | Date parts | Repeat `snapshot_date`; use them to group or filter, preferably via `dim_date` |
| fact_portfolio_snapshot | `is_return_suspect` | 0/1 flag | 3,875 rows flagged (returns such as 9,467% YTD). Use it to filter; SUM gives a count of suspect rows, not a business measure |
| fact_transactions | `txn_id` | Primary key | Identifier |
| fact_transactions | `client_id`, `advisor_id`, `security_id` | Foreign keys | Identifiers (`security_id` is blank on cash rows) |
| fact_transactions | `is_post_departure_txn` | 0/1 flag | 2,410 rows booked after the advisor left. A filter, not a measure |

### Numeric attributes in the dimension tables that should never be summed

| Table | Column | Why it should never be summed |
|---|---|---|
| dim_advisor | `years_experience` | A property of the person; the sum of 25 advisors' tenures is not a business quantity. Average it or put it into bands |
| dim_advisor | `aum_target_mm` | A target per advisor in $ millions. It must be compared with that advisor's actual AUM. Summing it across a fact join repeats it once per fact row |
| dim_client | `age` | A descriptive attribute; average it or put it into bands |
| dim_client | `initial_aum` | A one-off balance at onboarding (the client's starting point, possibly before 2020). Summing it through a fact table repeats it on every row. Current AUM comes from `fact_portfolio_snapshot` |
| dim_client | `zip_code` | Looks numeric, but it is a code: load it as Text (leading zeros, e.g. `03897`) |
| dim_client | `is_active` | A True/False flag; filter on it or count it |
| dim_date | `date_id`, `year`, `quarter`, `month`, `week_of_year` | Keys and calendar parts, used to group and sort, not to add |
| dim_date | `is_month_end`, `is_quarter_end`, `is_year_end`, `is_trading_day` | 0/1 flags for filtering |
| dim_security | `expense_ratio_bps` | A rate (blank for the 281 non-ETFs). Average it, weighted by holdings, never sum it |
| dim_security | `is_etf` | A True/False flag |
| all dimensions | `*_id`, `benchmark_id` in dim_security, `advisor_id` in dim_client | Keys |

`dim_benchmark` has no numeric attributes apart from its key.

### Proof in code

```bash
python scripts/03_measures.py  # run from HW05/, ~5 s
```

The script asserts the four reconciliations (fee amount, AUM basis, alpha, trade amount) and the one-benchmark-return-per-month check, then prints each "right way vs wrong way" comparison quoted above.

## Part E — Relationships and design questions

### The model built in Part D

[powerbi/hw05.pbix](powerbi/hw05.pbix) · [powerbi/model_view.png](powerbi/model_view.png)

All 13 foreign keys from Part A became relationships. Each one is **many-to-one (\*:1)** with the fact or child table on the many side, and a **single** cross-filter direction (the dimension filters the fact). 11 are active and 2 are inactive.

| # | From (many) | To (one) | Active | Reason |
|---|---|---|:---:|---|
| 1 | fact_fees[client_id] | dim_client[client_id] | ✓ | |
| 2 | fact_fees[advisor_id] | dim_advisor[advisor_id] | ✓ | |
| 3 | fact_fees[fee_date] | dim_date[date] | ✓ | |
| 4 | fact_portfolio_snapshot[client_id] | dim_client[client_id] | ✓ | |
| 5 | fact_portfolio_snapshot[advisor_id] | dim_advisor[advisor_id] | ✓ | |
| 6 | fact_portfolio_snapshot[benchmark_id] | dim_benchmark[benchmark_id] | ✓ | |
| 7 | fact_portfolio_snapshot[snapshot_date] | dim_date[date] | ✓ | |
| 8 | fact_transactions[client_id] | dim_client[client_id] | ✓ | |
| 9 | fact_transactions[advisor_id] | dim_advisor[advisor_id] | ✓ | |
| 10 | fact_transactions[security_id] | dim_security[security_id] | ✓ | Blank on cash rows, see (a) |
| 11 | fact_transactions[txn_date] | dim_date[date] | ✓ | |
| 12 | dim_client[advisor_id] | dim_advisor[advisor_id] | ✗ | Second path to dim_advisor, see (b) |
| 13 | dim_security[benchmark_id] | dim_benchmark[benchmark_id] | ✗ | Different meaning of "benchmark", see (d) |

`dim_date` is marked as the date table on `dim_date[date]`. No foreign key was left out. The only date-like column without a relationship is `dim_client[client_since]`, which is an attribute and not a key (Part A).

**Conformed dimensions.** `dim_client`, `dim_advisor` and `dim_date` are shared by all three fact tables. One slicer on client, advisor or date filters fees, snapshots and transactions together, so these are the dimensions that let a report compare revenue, AUM and activity side by side. `dim_benchmark` is used only by `fact_portfolio_snapshot`, and `dim_security` only by `fact_transactions`.

**Checks in Power BI** (as in the guide, verified in the saved report page):
- **Row counts:** the eight count cards match the handout: 25 advisors, 8 benchmarks, 2,500 clients, 1,827 dates, 500 securities, 122,197 fees, 129,547 snapshots and 298,572 transactions.
- **Blank security:** `dim_security[ticker]` against `fact_transactions[amount]` shows a single `(Blank)` row, which is the cash rows. There are no other blanks, so no orphan keys.
- **Advisor slicer:** a slicer on `dim_advisor[last_name]` filters all three facts.

### (a) Why do some transaction rows have no `security_id`, and is that a defect?

101,528 of the 298,572 transactions (34%) have a blank `security_id`. In [scripts/01_keys.py](scripts/01_keys.py), the blank rows are exactly the three cash transaction types: Deposit (35,956), Advisory Fee (35,742) and Withdrawal (29,830). Every Buy, Sell and Dividend row has a security, and all of those match `dim_security`. A deposit or withdrawal moves cash into or out of the account and an advisory fee is a cash debit, so there is no security to point to. This is not a defect: it is the expected shape of a transaction table that mixes trades with cash flows. I kept the relationship active and the column as Whole Number. In a visual by `dim_security`, these rows group under `(Blank)`, which should be read as "cash, no security", not as an orphan. A defect would be a non-blank `security_id` with no match, or a blank on a Buy/Sell/Dividend, and neither occurs. The cleaner long-term design would be an explicit "Cash / no security" member in `dim_security` (e.g. `security_id = 0`), so the blank gets a label. That is a new row, though, which this assignment rules out.

### (b) `advisor_id` is on `dim_client` and on all three facts. Which relationship(s) did I keep active, and why?

I kept the three **direct** relationships active: `fact_fees`, `fact_portfolio_snapshot` and `fact_transactions` → `dim_advisor`. I made `dim_client[advisor_id] → dim_advisor` **inactive**. With both active, each fact could reach `dim_advisor` by two paths (directly, and through `dim_client`), and Power BI allows only one active path between two tables. I chose the direct links for three reasons:

1. **Star, not snowflake.** Each fact is one hop from every dimension, which is simpler for report builders and for DAX in Assignment 6.
2. **The advisor belongs to the event.** `advisor_id` on a fact row records who was responsible for that fee, snapshot or trade. `dim_client[advisor_id]` only records the client's current advisor. If clients are ever reassigned, the fact's advisor gives the right historical credit and the client's advisor would not.
3. **It loses nothing today.** On all three facts, `advisor_id` agrees with `dim_client[advisor_id]` on 100% of rows ([scripts/01_keys.py](scripts/01_keys.py)), so an advisor slicer gives the same totals either way.

The inactive link stays in the model for questions about the client roster itself (e.g. "how many clients does each advisor have?" counts rows of `dim_client`, with no fact involved). DAX can switch it on with `USERELATIONSHIP` when needed. One warning: `fact_transactions` has 2,410 rows flagged `is_post_departure_txn`. They are still booked to the departed advisor, because the fact's `advisor_id` equals the client's advisor. So the data has no history of advisor changes, and the advisor dimension cannot show who took the client over.

### (c) The date dimension has its own `date_id`, but the facts store calendar dates. Which column did I join on, and why?

I joined `fee_date`, `snapshot_date` and `txn_date` to **`dim_date[date]`**, not `dim_date[date_id]`. The fact tables do not carry `date_id` at all: their date columns hold calendar dates (`2020-01-01`), while `date_id` is a sequence number (1 to 1,827). In [reports/date_join.csv](reports/date_join.csv), 100% of the values in all three fact date columns match `dim_date[date]` and 0% match `date_id`. A join to `date_id` would leave every fact row unmatched and every date slicer would show `(Blank)`. `dim_date[date]` is unique (1,827 dates in 1,827 rows) and covers 2020-01-01 to 2024-12-31, which includes every fact date, so it is a valid one side. Both sides are typed as Date (not Date/Time) so the values compare exactly, and `date` is also the column `dim_date` is marked on, which time-intelligence functions need. `date_id` stays as a harmless, unused key.

### (d) Star or snowflake: does anything connect one dimension to another? Did I keep it?

Yes, two links go from one dimension to another:

- **`dim_client[advisor_id] → dim_advisor`**: kept but **inactive**, for the reasons in (b). Each fact reaches `dim_advisor` directly, so this snowflake branch is not needed for filtering.
- **`dim_security[benchmark_id] → dim_benchmark`**: kept but **inactive**. It does not create an ambiguous path, so Power BI would allow it to be active. But "benchmark" means two different things in the two places. On `fact_portfolio_snapshot` it is the benchmark the **whole account** is measured against, and it follows the client's risk profile: only benchmarks 1, 3 and 8 are used (S&P 500 for aggressive, 60/40 Blend for balanced, Conservative Blend for conservative). On `dim_security` it is the index for **that holding's asset class** (benchmarks 1, 2, 3, 4, 5 and 7, e.g. Bloomberg Agg for bonds). If both were active, one benchmark slicer would filter snapshots by account benchmark and transactions by security benchmark at the same time, a mix of meanings that would mislead a reader. It can still be used on purpose with `USERELATIONSHIP`.

With both links inactive, the active model is a **star**: three fact tables in the middle and five dimensions, each one hop away. The two snowflake links are documented and kept available, not deleted, because they record real business facts (each client's assigned advisor; each security's reference index).

## Part F — Reflection

Three questions a Wildcat Capital manager might ask, one for each fact table, tested against the model in [powerbi/hw05.pbix](powerbi/hw05.pbix).

### Q1 (fact_fees): "How much fee revenue did each advisor bring in per quarter in 2024, split by fee type?"

**Yes, one visual, no DAX.** A matrix with `dim_advisor[last_name]` on rows, `dim_date[quarter]` and `fact_fees[fee_type]` on columns, Sum of `fact_fees[amount]` as values, and a `dim_date[year]` = 2024 filter. Fee `amount` is fully additive (Part C), every relationship on the path is active, and both `dim_advisor` and `dim_date` are conformed, so the default Sum is correct at every level: cell, quarter, advisor and grand total (2024: $48,714,005.93). This is the case the star schema handles best.

### Q2 (fact_portfolio_snapshot): "What was each advisor's AUM at the end of each quarter of 2024, compared with their AUM target?"

**No, not with a plain Sum.** `aum` is semi-additive (Part C). Monthly totals are correct, because there is one snapshot per client per month. But as soon as the visual rolls up to quarter or year, Power BI's default Sum adds the three monthly balances together. For Q4 2024 that gives $36.8 bn instead of the firm's actual $12.7 bn. Getting the closing balance needs a DAX measure (e.g. `CALCULATE(SUM(aum), LASTDATE(dim_date[date]))` or `CLOSINGBALANCEQUARTER`), which is the workaround this question does not allow. A visual filter on the last month of each quarter is a partial workaround. However, snapshots are dated the **1st** of the month, so the "December" figure is really the position at the start of December, not year-end, and `dim_date[is_quarter_end]` flags 31 March, 30 June, etc., which never match a snapshot date. The target comparison has a second issue: `aum_target_mm` is in millions on the dimension and `aum` is in dollars on the fact, so they cannot be compared without a calculation.

**Schema changes that would fix it:**
- Store the snapshot on the **last day of the month** (or add a `period_end_date` column) so that `dim_date[is_month_end]` / `is_quarter_end` / `is_year_end` filter the closing balances directly. A quarter-end AUM visual then needs only an `is_quarter_end = 1` filter, with no measure.
- Hold `aum_target` in **dollars**, the same unit as `aum`.
- The real fix for semi-additivity is a measure, so in Assignment 6 I expect `aum` to be used only through closing-balance and average-balance measures, never the default Sum.

### Q3 (fact_transactions): "How much net new money (deposits minus withdrawals) did each advisor bring in during 2024?"

**No, not as a single number per advisor.** Every `amount` is positive, and the direction lives in `txn_type` (Part C). A matrix with advisors on rows, `txn_type` on columns and Sum of `amount` shows deposits ($410.5 m in 2024) and withdrawals ($333.0 m) **side by side**, but cannot subtract them. Filtering to both types and summing gives $743.6 m, which adds outflows to inflows. The net ($77.5 m) needs a DAX measure (`CALCULATE` on Deposit minus `CALCULATE` on Withdrawal).

**Schema change that would fix it:** add a signed **`net_flow_amount`** column to `fact_transactions`: +`amount` for Deposit, −`amount` for Withdrawal, 0 for trades, dividends and fees. A cleaner alternative is a small `dim_txn_type` with a `flow_sign` and a `category` (trade / income / external flow / fee), which replaces the free-text `txn_type` and makes the grouping consistent. With the signed column, Sum gives net new money in any visual.

A second limit hides in this question. "Each advisor" means the advisor at the time of the deposit, and the model cannot always say who that was. The 2,410 transactions flagged `is_post_departure_txn` are still booked to the advisor who had left (Part E (b)), and `dim_advisor` has no start or departure date. Fixing that needs either a **type 2 slowly changing `dim_advisor`** / a client-advisor assignment table with `valid_from` / `valid_to` dates, or the fact's `advisor_id` loaded as the advisor on the transaction date.

### Assessment

| Question | Fact | One visual, no DAX? | What blocks it | Schema fix |
|---|---|:---:|---|---|
| Q1 fee revenue by advisor, quarter, type | fact_fees | ✓ | — | — |
| Q2 quarter-end AUM vs target | fact_portfolio_snapshot | ✗ | `aum` is semi-additive; snapshots dated the 1st; target in different units | Month-end snapshot dates; target in dollars; closing-balance measure |
| Q3 net new money by advisor | fact_transactions | ✗ | Unsigned `amount`, direction in `txn_type`; no advisor history | Signed `net_flow_amount` (or `dim_txn_type` with a sign); type 2 advisor history |

The model is reliable for **additive** questions: fee revenue, trade and cash-flow volumes by type, and counts of clients, trades and fees, sliced by any conformed dimension. It is weak on anything that needs a **balance at a point in time**, a **rate or return across many clients** (AUM-weighted returns, alpha, effective fee rate and cash share all need DAX, Part C), a **signed flow**, or **history** (advisor changes, and holdings: there is no positions table, and `shares` traded cannot rebuild a position without a starting balance). Most of those gaps are expected in a star schema and are solved with measures in Assignment 6. The two I would fix in the schema itself are the 1st-of-month snapshot date and the unsigned transaction amount, because each one forces a workaround on every report that touches it.

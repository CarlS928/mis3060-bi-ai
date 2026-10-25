# Wildcat Capital: Data Cleaning Report

**To:** Portfolio Committee  **Re:** Quality of the data warehouse extract (8 tables, 2020–2024)

## Executive summary

We audited all eight tables in the warehouse extract: 555,401 rows covering 2,525 client records, 500 securities, 122,197 monthly fee charges, 129,547 monthly account snapshots and 298,772 transactions. The core of the data is sound. Fees recompute exactly from AUM × fee rate on all 122,197 charges, and the AUM each fee is charged on matches that month's account snapshot in every case.

The extract did have defects that would have broken reporting. The two most serious:

- **The security link was broken.** Securities could not be linked to any transaction, because their IDs were stored as "45.0" instead of "45". In raw form, 0% of trades joined to the security list.
- **Some records could not be trusted as they stood.** 25 clients appeared twice, 200 transactions ($10.9 M) belonged to clients who do not exist, and 836 purchases were recorded with negative share counts.

After cleaning, every one of the 13 table relationships matches at 100%, and rule failures fell from 3,262 to 75. The 75 that remain are clients with no risk profile on file. They are deliberately left unresolved because they need a compliance follow-up, not a data guess. No value was invented. 225 rows were set aside (not deleted) and can be traced or re-loaded.

## Cleaning summary

| Issue | Table | Rows | Action | How we confirmed the fix |
|---|---|---:|---|---|
| Security ID stored as "45.0" | Transactions | 197,044 | Converted to "45" | Match to security list went from 0% to 100% |
| Client entered twice (last name off by one letter) | Clients | 25 | Set aside | Identical on every other field; 0 fees, snapshots or trades used the copy |
| Client ID not in client list | Transactions | 200 ($10.9 M) | Set aside | Not found in clients, fees or snapshots, so it cannot be remapped |
| Negative shares on purchases | Transactions | 835 | Sign corrected | Shares × price = amount on every one, to the cent (the 836th was an orphan row, set aside) |
| Return stored as "9.28%" text | Snapshots | 300 | Converted to 0.0928 | Return − benchmark = alpha holds on all 300 |
| State written in full ("Pennsylvania") | Clients | 77 | Standardized to "PA" | All states now valid 2-letter codes |
| Risk profile blank | Clients | 75 | Labelled "Unknown" | Not guessed (see judgment call 2) |
| Weekend trade dates | Transactions | 40,630 | Flagged | 28.4% of trades; date kept |
| Account balance at a $1,000 floor | Snapshots / Fees | 420 / 386 | Flagged | Agrees with returns and fees; true balance unknown |
| Activity after an account's last snapshot | Transactions | 2,410 | Flagged | 131 inactive clients |

### Scorecard (raw → clean)

| Table | Completeness | Key uniqueness | Type validity | Rule pass | Referential match |
|---|---|---|---|---|---|
| Clients | 99.785% → 99.786% | 98.02% → 100% | 100% → 100% | 99.32% → 99.667% | 100% → 100% |
| Snapshots | 100% → 100% | 100% → 100% | 99.981% → 100% | 99.954% → 100% | 100% → 100% |
| Transactions | 100% → 100% | 100% → 100% | 90.545% → 100% | 99.89% → 100% | 81.95% → 100% |
| Fees, Advisors, Dates, Securities, Benchmarks | 100% | 100% | 100% | 100% | 100% |

Client completeness barely moves, on purpose: "Unknown" is still counted as missing.

## Key judgment calls

**1. Duplicate clients were set aside, not merged.** Clients 2501–2525 copy an existing client exactly (same age, address, AUM to the cent, advisor and start date), and the last names differ only by one letter (e.g. Taylor / Taylo). *Justification:* two different people would not share every one of those details, and no fee, snapshot or trade refers to the copies, so removing them loses no activity. Kept, they would add 1% to client counts. *Risk:* if a pair really were two people, we under-count one client. The copy is preserved in the audit folder.

**2. Missing risk profiles were labelled "Unknown", not inferred.** All 75 such clients are benchmarked against the 60/40 blend, the benchmark used for "Balanced" clients. *Justification:* the blend could equally be the system default when no profile exists. A suitability profile is a regulatory record, and recording "Balanced" without a questionnaire would hide a compliance gap. *Risk:* reports by risk level show an "Unknown" group of 75 clients. We recommend that advisors complete these profiles.

**3. Orphan transactions were set aside rather than re-assigned.** The 200 transactions carry 200 different client IDs (2702–3192) that appear nowhere else. *Justification:* the advisor on each row is valid, but an advisor has about 100 clients, so any re-assignment would be a guess. *Risk:* advisor activity totals exclude $10.9 M (0.07% of $16.16 B). If the client master is simply incomplete, the rows can be re-loaded unchanged.

**4. Negative purchase quantities were corrected; weekend trade dates were not.** For the 835 negative-share purchases, the dollar amount independently proves the correct quantity. Only the sign was wrong, so we fixed it. Weekend trade dates have no such proof: the real trade date could be Friday or Monday. We flagged those 40,630 trades instead of moving them. *Risk:* daily trading charts show weekend activity unless the flag is used as a filter.

## Limitations: what the committee should not rely on yet

- **Two fee sources disagree.** The fee table (total $204.7 M) and the "Advisory Fee" debits in transactions (total $263.7 M) match in 0 of 30,679 client-months. Use the fee table, which recomputes exactly, for revenue, and never add the two together.
- **Dividend figures look like trade values.** Dividend amounts equal shares × price ($3.45 B in total, against $204.7 M in fees), and a single security's price ranges from about $10 to $500 over the period. With no dividend rates or price history in the extract, dividend income should be treated as unverified.
- **7,350 account-months (5.7%) have no fee charged.** These could be waivers or billing misses. This needs an operations review, not a data fix.
- **Extreme returns are real arithmetic, not errors.** 498 snapshots show YTD returns below −90% and 977 above +100%. Most are small accounts near the $1,000 floor. Use AUM-weighted returns in committee packs, because simple averages are distorted.
- **The trading-day calendar is weekdays only.** Market holidays such as 1 January and 25 December are counted as trading days.
- **Client tier is the tier at onboarding.** 647 clients would fall in a different tier on today's AUM.

---
*Sources: `reports/data_quality_scorecard.csv`, `data/audit/cleaning_log.csv`, `reports/reconciliations.csv`, `reports/dq_summary_raw.csv`, `decision_log.md`.*

AI-assisted report — reviewed for factual accuracy on 2026-10-25 by Carl Soderman

"""Check the monthly table built by wildcat_data.py (Checkpoint 2a)."""

import pandas as pd

import wildcat_data

# Show all columns side by side instead of cutting them off with "..."
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)

monthly = wildcat_data.build_monthly(wildcat_data.load_tables())

# (1) Size of the table
rows, cols = monthly.shape
print(f"(1) Rows: {rows:,}   Columns: {cols}")

# (2) Column names, in order
print("(2) Columns:", ", ".join(monthly.columns))

# (3) First five rows
print("(3) First five rows:")
print(monthly.head(5).to_string(index=False))

# (4) First and last month
first = monthly["month"].min().date()
last = monthly["month"].max().date()
print(f"(4) First month: {first}   Last month: {last}")

# (5) Rows that share month + client_tier + advisor_id with another row
dupes = monthly.duplicated(["month", "client_tier", "advisor_id"], keep=False).sum()
print(f"(5) Duplicate month x tier x advisor rows: {dupes}")

# (6) Empty (missing) values anywhere in the table
missing = monthly.isna().sum().sum()
print(f"(6) Missing values: {missing}")

# ---------------------------------------------------------------------------
# Checkpoint 2b: the 2024 KPIs (all tiers, all regions)
# ---------------------------------------------------------------------------
y2024 = monthly[monthly["year"] == 2024]
print()
print("2024 KPIs (all tiers, all regions):")
print("  Ending AUM:        ", wildcat_data.money(wildcat_data.ending_aum(y2024)))
print("  Total fees:        ", wildcat_data.money(wildcat_data.total_fees(y2024)))
print("  Net flows:         ", wildcat_data.money(wildcat_data.net_flows(y2024)))
print(f"  Effective fee rate: {wildcat_data.effective_fee_rate_bps(y2024):.1f} bps")

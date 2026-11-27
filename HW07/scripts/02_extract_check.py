"""HW7 Part D.3: check data/growth_extract.csv against the reconciled tier and region rows.

The 2024 rows of the extract (one per tier x region) are summed to each tier and to each region
and compared with the matching rows of reports/kpi_reconciliation.csv, on both the Power BI and
the pandas side. Balances (ending_aum, ending_aum_ly) may be summed here because all rows are
the same snapshot date (one year); flows (net_flows, market_change) are additive anyway.

Output: reports/extract_check.csv
    level, member, column, extract_value, powerbi_value, pandas_value, diff_vs_powerbi, match
"""

from pathlib import Path
import sys

import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
EXTRACT = HW_DIR / "data" / "growth_extract.csv"
REC = HW_DIR / "reports" / "kpi_reconciliation.csv"
OUT = HW_DIR / "reports" / "extract_check.csv"
YEAR, TOL = 2024, 0.01
COLUMNS = {"ending_aum": "Ending AUM", "ending_aum_ly": "Ending AUM LY",
           "net_flows": "Net Flows", "market_change": "Market Change"}


def main():
    ext = pd.read_csv(EXTRACT)
    ext = ext[ext["year"] == YEAR]
    assert len(ext) == 15, f"expected 15 rows for {YEAR}, found {len(ext)}"
    rec = pd.read_csv(REC, dtype={"powerbi_value": str})
    rec["powerbi_value"] = pd.to_numeric(rec["powerbi_value"], errors="coerce")
    rec["pandas_value"] = pd.to_numeric(rec["pandas_value"], errors="coerce")

    out = []
    for level, key, prefix in [("tier", "client_tier", "tier="), ("region", "region", "region=")]:
        sums = ext.groupby(key)[list(COLUMNS)].sum()
        for member, row in sums.iterrows():
            for col, measure in COLUMNS.items():
                r = rec[(rec["measure"] == measure) & (rec["slice"] == f"{prefix}{member}|year={YEAR}")]
                assert len(r) == 1, f"no reconciliation row for {measure} {member}"
                pbi, pdv = r["powerbi_value"].iloc[0], r["pandas_value"].iloc[0]
                diff = abs(row[col] - pbi)
                out.append({"level": level, "member": member, "column": col, "extract_value": row[col],
                            "powerbi_value": pbi, "pandas_value": pdv, "diff_vs_powerbi": diff,
                            "match": diff <= TOL})
    # Firm total: all 15 rows vs the Page 1 cards
    for col, measure in COLUMNS.items():
        r = rec[(rec["measure"] == measure) & (rec["slice"] == f"year={YEAR}")]
        pbi, pdv = r["powerbi_value"].iloc[0], r["pandas_value"].iloc[0]
        diff = abs(ext[col].sum() - pbi)
        out.append({"level": "firm", "member": "All", "column": col, "extract_value": ext[col].sum(),
                    "powerbi_value": pbi, "pandas_value": pdv, "diff_vs_powerbi": diff, "match": diff <= TOL})

    df = pd.DataFrame(out)
    df.to_csv(OUT, index=False)
    ok = int(df["match"].sum())
    print(f"{ok} of {len(df)} rows match -> reports/{OUT.name}  (max diff ${df['diff_vs_powerbi'].max():.4f})")
    if ok != len(df):
        print(df[~df["match"]].to_string(index=False))
        sys.exit(1)


if __name__ == "__main__":
    main()

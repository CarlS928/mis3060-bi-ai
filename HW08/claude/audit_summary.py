"""Audit the About-page summary: every number in it is recomputed from wildcat/metrics.py.

Run from hw08/:  python claude/audit_summary.py
Exits with code 1 if a number in claude/md_summary.md no longer matches the data,
or if the summary falls outside 120-150 words.
"""

import re
import sys
from pathlib import Path

HW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HW))

from wildcat import data  # noqa: E402
from wildcat import metrics as m  # noqa: E402

SUMMARY_FILE = HW / "claude" / "md_summary.md"

tables = data.load_tables()
monthly = data.build_monthly(tables)
clients = data.client_snapshots(tables)
y2024 = monthly[monthly["year"] == 2024]
firm = m.growth_split(monthly, 2024)


def tier(name):
    return monthly[monthly["client_tier"] == name]


uhnw = m.growth_split(tier("UHNW"), 2024)
retail = m.growth_split(tier("Retail"), 2024)
retail_alpha = m.weighted_alpha(tier("Retail")[tier("Retail")["year"] == 2024])

gaps = {}
for (advisor, _), book in monthly.groupby(["advisor", "region"]):
    gaps[advisor] = m.growth_split(book, 2024)["aum_yoy"] - firm["aum_yoy"]
flags = {a: m.growth_gap_flag(g) for a, g in gaps.items()}

summary = data.client_year_summary(clients[clients["year"].isin([2023, 2024])], 2024)
clean = summary[summary["suspect_months"] == 0]

# (text in the summary, computed value shown the same way, metric function, test / reconciliation row)
CHECKS = [
    ("$2.08B", m.money(firm["aum_change"]), "growth_split → aum_change",
     "test_2024_growth_split; A6 Ending AUM − Ending AUM LY | year=2024"),
    ("+19.6%", m.pct(firm["aum_yoy"], signed=True), "growth_split → aum_yoy",
     "test_2024_growth_split; A6 AUM YoY % | year=2024 = 19.583%"),
    ("$10.64B", m.money(firm["ending_aum_ly"]), "growth_split → ending_aum_ly",
     "test_2024_growth_split; A6 Ending AUM LY | year=2024"),
    ("$12.73B", m.money(firm["ending_aum"]), "ending_aum",
     "test_2024_firm_kpis; A6 Ending AUM | year=2024; Part D table row 1"),
    ("$2.01B", m.money(firm["market_change"]), "growth_split → market_change",
     "test_2024_growth_split; A7 Market Change | year=2024; Part D table row 3"),
    ("96%", f"{firm['market_change'] / firm['aum_change']:.0%}", "market_change ÷ aum_change",
     "derived: $2,007,087,286.60 ÷ $2,084,600,341.86 = 96.3%"),
    ("$77.5M", m.money(firm["net_flows"]), "net_flows",
     "test_2024_firm_kpis; A7 Net Flows | year=2024; Part D table row 2"),
    ("4%", f"{firm['net_flows'] / firm['aum_change']:.0%}", "net_flows ÷ aum_change",
     "derived: $77,513,055.26 ÷ $2,084,600,341.86 = 3.7%"),
    ("0.73%", m.pct(firm["organic_growth"], digits=2), "growth_split → organic_growth",
     "test_2024_growth_split; A6 Organic Growth Rate | year=2024; Part D table row 4"),
    ("76%", f"{uhnw['aum_change'] / firm['aum_change']:.0%}", "growth_split (UHNW) ÷ firm",
     "test_2024_segment_uhnw; derived: $1,580,576,488.73 ÷ $2,084,600,341.86 = 75.8%"),
    ("$8.1M", m.money(uhnw["net_flows"]), "growth_split (UHNW) → net_flows",
     "test_2024_segment_uhnw; A7 Net Flows | tier=UHNW"),
    ("$44.2M", m.money(retail["net_flows"]), "growth_split (Retail) → net_flows",
     "A7 Net Flows | tier=Retail = $44,184,047.61"),
    ("57%", f"{retail['net_flows'] / firm['net_flows']:.0%}", "net_flows (Retail) ÷ firm",
     "derived: $44,184,047.61 ÷ $77,513,055.26 = 57.0%"),
    ("+2.40%", m.pct(retail_alpha, digits=2, signed=True), "weighted_alpha (Retail)",
     "test_alpha_excludes_suspect_returns; A6 AUM-Weighted Alpha | tier=Retail"),
    ("+1.45%", m.pct(m.weighted_alpha(y2024), digits=2, signed=True), "weighted_alpha",
     "test_2024_balances_and_rates; A6 AUM-Weighted Alpha | year=2024"),
    ("25 advisors", f"{len(gaps)} advisors", "growth_split per advisor",
     "Advisor Explorer scorecard, 2024 defaults"),
    ("three", ["zero", "one", "two", "three", "four", "five"][list(flags.values()).count("Ahead of firm")],
     "growth_gap_flag", "test_growth_gap_flag; Advisor Explorer headline (3 ahead)"),
    ("Cynthia Diaz", "Cynthia Diaz" if flags.get("Cynthia Diaz") == "Behind firm" else "?",
     "growth_gap_flag (−2.95 pts)", "Advisor Explorer scorecard"),
    ("Jill Rhodes", "Jill Rhodes" if flags.get("Jill Rhodes") == "Behind firm" else "?",
     "growth_gap_flag (−1.95 pts)", "Advisor Explorer scorecard"),
    ("890", f"{(clean['alpha_signal'] == 'Outperforming').sum():,}", "client_year_summary → alpha_signal",
     "Client Explorer headline, 2024 defaults (suspect returns excluded)"),
    ("2,151", f"{len(clean):,}", "client_year_summary", "Client Explorer 'Clients listed', 2024 defaults"),
]


def summary_text():
    """The summary paragraph: the block quote under '## Summary'."""
    text = SUMMARY_FILE.read_text(encoding="utf-8")
    body = text.split("## Summary", 1)[1].split("##", 1)[0]
    return " ".join(line.lstrip("> ").strip() for line in body.splitlines() if line.startswith(">"))


def main():
    text = summary_text()
    words = len(re.findall(r"[A-Za-z0-9$+%.,'’-]+", text))
    ok = 120 <= words <= 150
    print(f"Summary: {words} words ({'OK' if ok else 'OUTSIDE 120-150'})\n")
    print(f"{'in text':<14} {'computed':<14} {'match':<6} function")
    for shown, computed, function, _ in CHECKS:
        match = shown == computed and shown in text
        ok &= match
        print(f"{shown:<14} {computed:<14} {'yes' if match else 'NO':<6} {function}")
    print("\nAll numbers verified." if ok else "\nAUDIT FAILED.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

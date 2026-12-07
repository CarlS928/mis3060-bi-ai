"""Tests for wildcat/metrics.py against the verified Assignment 6 values.

Run from the hw08/ folder:  pytest -q

Expected values come from the reconciled Assignment 6 and 7 outputs (Power BI = pandas):
  HW06/reports/measure_reconciliation.csv   (A6: every measure by year and tier)
  HW07/reports/kpi_reconciliation.csv       (A7: the 2024 growth split by tier and region)
  ICE 13 Checkpoint 2b                      ($12.73B, $48.7M, $77.5M, 45.5 bps)
The tests call the metric functions on the tables from wildcat/data.py, the
same functions the app pages call. They never import the app.
"""

import math

import pytest

from wildcat import data
from wildcat import metrics as m

CENT = 0.01        # currency tolerance (as in Assignments 6 and 7)
RATIO = 1e-9       # ratio tolerance


@pytest.fixture(scope="module")
def tables():
    return data.load_tables()


@pytest.fixture(scope="module")
def monthly(tables):
    return data.build_monthly(tables)


@pytest.fixture(scope="module")
def clients(tables):
    return data.client_snapshots(tables)


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


# --- The monthly table -------------------------------------------------------

def test_monthly_table_shape(monthly):
    """ICE 13 Checkpoint 2a: 4,500 rows, one per month x tier x advisor, no gaps."""
    assert len(monthly) == 4_500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()
    assert monthly.isna().sum().sum() == 0
    assert monthly["month"].min().strftime("%Y-%m-%d") == "2020-01-01"
    assert monthly["month"].max().strftime("%Y-%m-%d") == "2024-12-01"


# --- 2024 firm level (ICE 13 Checkpoint 2b, Assignment 6) ---------------------

def test_2024_firm_kpis(y2024):
    """Ending AUM, Total Fees, Net Flows and Effective Fee Rate for 2024, all tiers and regions."""
    assert m.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=CENT)
    assert m.total_fees(y2024) == pytest.approx(48_714_005.93, abs=CENT)
    assert m.net_flows(y2024) == pytest.approx(77_513_055.26, abs=CENT)
    assert m.effective_fee_rate_bps(y2024) == pytest.approx(45.5323, abs=1e-4)


def test_2024_checkpoint_display(y2024):
    """The same four KPIs as the app shows them (ICE 13 Checkpoint 2b)."""
    assert m.money(m.ending_aum(y2024)) == "$12.73B"
    assert m.money(m.total_fees(y2024)) == "$48.7M"
    assert m.money(m.net_flows(y2024)) == "$77.5M"
    assert f"{m.effective_fee_rate_bps(y2024):.1f}" == "45.5"


def test_2024_balances_and_rates(y2024):
    """Assignment 6 measures 2, 3, 7 and 9-10 for 2024 at the firm level."""
    assert m.ending_clients(y2024) == 2_325
    assert m.avg_aum_per_client(y2024) == pytest.approx(5_475_084.765101075, abs=CENT)
    assert m.fee_yield_bps(y2024) == pytest.approx(43.154344109040835, rel=RATIO)
    assert m.weighted_alpha(y2024) == pytest.approx(0.01447994680056427, rel=RATIO)
    assert m.alpha_signal(m.weighted_alpha(y2024)) == "In line"


# --- 2024 growth split (Assignment 7 Page 1) ----------------------------------

def test_2024_growth_split(monthly):
    """Ending AUM LY, YoY %, Market Change and Organic Growth for 2024 (A7 cards and waterfall)."""
    g = m.growth_split(monthly, 2024)
    assert g["ending_aum"] == pytest.approx(12_729_572_078.86, abs=CENT)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)
    assert g["aum_yoy"] == pytest.approx(0.19582957976434134, rel=RATIO)
    assert g["net_flows"] == pytest.approx(77_513_055.26, abs=CENT)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.007281659094554338, rel=RATIO)
    # The waterfall adds up: LY + flows + market = this year's AUM.
    assert g["ending_aum_ly"] + g["net_flows"] + g["market_change"] == pytest.approx(g["ending_aum"], abs=CENT)


# --- One segment: a client tier and a region ----------------------------------

def test_2024_segment_uhnw(monthly):
    """UHNW, 2024: the A7 tier split row and the A7 Page 2 (Segment Detail) cards."""
    uhnw = monthly[monthly["client_tier"] == "UHNW"]
    g = m.growth_split(uhnw, 2024)
    assert g["ending_aum"] == pytest.approx(9_647_598_426.64, abs=CENT)
    assert g["ending_aum_ly"] == pytest.approx(8_067_021_937.91, abs=CENT)
    assert g["net_flows"] == pytest.approx(8_101_601.39, abs=CENT)
    assert g["market_change"] == pytest.approx(1_572_474_887.34, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.0010042865201503285, rel=RATIO)

    this_year = uhnw[uhnw["year"] == 2024]
    assert m.ending_clients(this_year) == 244
    assert m.fee_yield_bps(this_year) == pytest.approx(36.14221284927203, rel=RATIO)
    assert m.weighted_alpha(this_year) == pytest.approx(0.014096625252727847, rel=RATIO)
    assert m.alpha_signal(m.weighted_alpha(this_year)) == "In line"


def test_2024_segment_northeast(monthly):
    """Northeast, 2024: the A7 region split row (region comes from the fact table's advisor)."""
    g = m.growth_split(monthly[monthly["region"] == "Northeast"], 2024)
    assert g["ending_aum"] == pytest.approx(4_530_738_631.38, abs=CENT)
    assert g["ending_aum_ly"] == pytest.approx(3_795_456_741.84, abs=CENT)
    assert g["net_flows"] == pytest.approx(32_200_393.44, abs=CENT)
    assert g["market_change"] == pytest.approx(703_081_496.10, abs=CENT)


def test_segments_add_up_to_the_firm(monthly):
    """Balances can be added across tiers at the same date; the three tiers equal the firm."""
    tiers = [m.growth_split(monthly[monthly["client_tier"] == t], 2024) for t in ["Retail", "HNW", "UHNW"]]
    firm = m.growth_split(monthly, 2024)
    for key in ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]:
        assert sum(t[key] for t in tiers) == pytest.approx(firm[key], abs=CENT)


# --- Trap test: a balance is not a sum of months -----------------------------

def test_trap_ending_aum_is_not_a_sum_of_months(y2024):
    """Summing 12 monthly balances gives $135.5B (A6 'AUM naive SUM'), not the true $12.73B."""
    naive = y2024["ending_aum"].sum()
    assert naive == pytest.approx(135_459_843_783.73, abs=CENT)
    assert m.ending_aum(y2024) != pytest.approx(naive)
    assert m.ending_aum(y2024) == pytest.approx(y2024.loc[y2024["month"] == y2024["month"].max(),
                                                          "ending_aum"].sum(), abs=CENT)
    assert naive / m.ending_aum(y2024) > 10          # about 12 months of the same money


def test_trap_rates_are_not_averaged(y2024):
    """The fee rate is rebuilt from sums; the average of 300 monthly rates is a different number."""
    rows = y2024[y2024["fee_basis"] > 0]
    averaged = (rows["fees"] * 12 * 10_000 / rows["fee_basis"]).mean()
    assert abs(averaged - m.effective_fee_rate_bps(y2024)) > 1      # off by more than 1 bps


# --- First year: no prior year ------------------------------------------------

def test_first_year_has_no_prior_year(monthly):
    """2020 has no 2019: LY, YoY %, Market Change and Organic Growth are NaN, never 0."""
    g = m.growth_split(monthly, 2020)
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=CENT)
    for key in ["ending_aum_ly", "aum_change", "aum_yoy", "market_change", "organic_growth"]:
        assert math.isnan(g[key]), key
    assert g["net_flows"] > 0                         # flows in 2020 still count
    assert m.money(g["market_change"]) == "n/a"       # shown as n/a, not $nanK
    assert m.pct(g["organic_growth"]) == "n/a"


def test_every_year_matches_assignment_6(monthly):
    """Ending AUM and AUM YoY % for each year (A6 measure 1 and 4)."""
    expected = {
        2020: (8_130_190_789.37, None),
        2021: (10_010_301_949.11, 0.2312505583753576),
        2022: (9_308_159_286.53, -0.07014200632004175),
        2023: (10_644_971_737.00, 0.14361727268725663),
        2024: (12_729_572_078.86, 0.19582957976434134),
    }
    for year, (aum, yoy) in expected.items():
        g = m.growth_split(monthly, year)
        assert g["ending_aum"] == pytest.approx(aum, abs=CENT), year
        if yoy is None:
            assert math.isnan(g["aum_yoy"])
        else:
            assert g["aum_yoy"] == pytest.approx(yoy, rel=RATIO), year


# --- Alpha: suspect returns excluded ------------------------------------------

def test_alpha_excludes_suspect_returns(clients):
    """Retail 2024: 2.40% without suspects (A6), 7.62% if the 148 suspect rows were kept."""
    retail = clients[(clients["client_tier"] == "Retail") & (clients["year"] == 2024)]
    assert m.weighted_alpha(retail) == pytest.approx(0.024041008923824755, rel=RATIO)
    assert m.alpha_signal(m.weighted_alpha(retail)) == "Outperforming"

    last = retail[retail["month"] == retail["month"].max()]
    with_suspects = (last["ending_aum"] * last["active_alpha_ytd"]).sum() / last["ending_aum"].sum()
    assert with_suspects == pytest.approx(0.07622404106069809, rel=RATIO)


def test_alpha_does_not_fall_back_to_an_earlier_month(clients):
    """Client 1796's last five 2024 returns are suspect: alpha is NaN, not July's +37.5%."""
    one = clients[(clients["client_id"] == 1796) & (clients["year"] == 2024)]
    assert math.isnan(m.weighted_alpha(one))
    assert m.alpha_signal(m.weighted_alpha(one)) is None


def test_client_table_matches_firm(clients):
    """The client-month table gives the same firm KPIs as the monthly table."""
    c2024 = clients[clients["year"] == 2024]
    assert m.ending_aum(c2024) == pytest.approx(12_729_572_078.86, abs=CENT)
    assert m.ending_clients(c2024) == 2_325
    assert m.weighted_alpha(c2024) == pytest.approx(0.01447994680056427, rel=RATIO)


def test_departed_clients_are_not_in_ending_aum(clients):
    """2023: 162 clients left during the year. Their last balances are flagged, not counted.

    Adding every client's own last balance is the A6 Part C(a) SUMX trap: it gives
    $11.00B instead of the 2023 Ending AUM of $10.64B.
    """
    summary = data.client_year_summary(clients[clients["year"].isin([2022, 2023])], 2023)
    active = summary[summary["active_at_year_end"]]
    assert len(active) == 2_325
    assert (~summary["active_at_year_end"]).sum() == 162
    assert active["ending_aum"].sum() == pytest.approx(10_644_971_737.00, abs=CENT)
    assert summary["ending_aum"].sum() > active["ending_aum"].sum() + 350e6


# --- Formatting and thresholds -------------------------------------------------

@pytest.mark.parametrize("value, text", [
    (12_729_572_078.86, "$12.73B"),
    (77_513_055.26, "$77.5M"),
    (-1_200_000, "-$1.2M"),                 # sign first, not $-1.2M
    (-777_687_000, "-$777.7M"),             # 2022 Market Change
    (512_000, "$512K"),
    (850, "$850"),
    (float("nan"), "n/a"),                  # not $nanK
    (None, "n/a"),
])
def test_money_format(value, text):
    assert m.money(value) == text


@pytest.mark.parametrize("alpha, signal", [
    (0.02, "Outperforming"), (0.0199, "In line"), (0.0, "In line"),
    (-0.0199, "In line"), (-0.02, "Lagging"), (float("nan"), None),
])
def test_alpha_signal_thresholds(alpha, signal):
    assert m.alpha_signal(alpha) == signal


@pytest.mark.parametrize("gap, flag", [
    (0.015, "Ahead of firm"), (0.0149, "In line"), (-0.0149, "In line"),
    (-0.015, "Behind firm"), (float("nan"), "n/a"),
])
def test_growth_gap_flag(gap, flag):
    assert m.growth_gap_flag(gap) == flag

import pandas as pd
import pytest

from pipeline.clean import per_capita_check, solar_comparison


def test_renewable_and_fossil_columns_sum_to_the_total():
    gen = pd.read_csv("data/processed/egypt_generation.csv", index_col="year")
    parts = gen[["gas", "other_fossil", "coal", "hydro", "solar", "wind", "bioenergy"]].sum(axis=1)
    assert (parts - gen["total_generation"]).abs().max() < 0.05


def test_shares_are_percentages_that_add_up():
    gen = pd.read_csv("data/processed/egypt_generation.csv", index_col="year")
    total = gen["renewables_share_pct"] + gen["fossil_share_pct"]
    assert ((total - 100).abs() < 0.5).all()
    assert gen["renewables_share_pct"].between(0, 100).all()


def test_no_year_is_silently_interpolated():
    gen = pd.read_csv("data/processed/egypt_generation.csv", index_col="year")
    years = list(gen.index)
    assert years == list(range(years[0], years[-1] + 1))


def test_per_capita_gap_is_computed_both_ways():
    index = pd.Index([2020], name="year")
    generation = pd.DataFrame({"total_generation": [200.0]}, index=index)
    wb = pd.DataFrame({"population": [100_000_000.0],
                       "electricity_use_kwh_per_capita": [1500.0]}, index=index)
    table = per_capita_check(generation, wb)
    assert table["ember_kwh_per_capita"].iloc[0] == pytest.approx(2000.0, rel=1e-3)
    assert table["gap_pct"].iloc[0] == pytest.approx(-25.0, rel=1e-2)


def test_solar_comparison_keeps_only_overlapping_years():
    gen = pd.DataFrame({"solar_capacity_gw": [1.0, 2.0]}, index=pd.Index([2020, 2021], name="year"))
    owid = pd.DataFrame({"owid_solar_gw": [2.1, 3.1]}, index=pd.Index([2021, 2022], name="year"))
    merged = solar_comparison(gen, owid)
    assert list(merged.index) == [2021]
    assert merged["difference_gw"].iloc[0] == pytest.approx(-0.1, rel=1e-2)

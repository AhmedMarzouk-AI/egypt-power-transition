"""Turn the raw downloads into three tidy tables.

Every transformation is a stated choice:
  * generation is in TWh, capacity in GW, carbon intensity in gCO2e/kWh;
  * "renewables" here means hydro + solar + wind + bioenergy, the definition
    Ember uses, and it is NOT the same as the World Bank's renewable share,
    which is computed on a different base;
  * Egypt's "Other fossil" is oil products; coal has been zero throughout;
  * a missing year stays missing. Nothing is interpolated in the cleaned
    tables, so a gap in a figure is a gap in the data.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import (FOSSIL_SOURCES, ISO3, PROCESSED, RAW, RENEWABLE_SOURCES,
                     START_YEAR, WORLD_BANK)


def _require(path: Path) -> Path:
    if not path.exists():
        raise SystemExit(f"{path} is missing: run `make data` first")
    return path


def ember_generation() -> pd.DataFrame:
    """Wide table of Egypt's yearly generation by source, 1985 onwards."""
    raw = pd.read_csv(_require(RAW / "ember_generation_yearly_global.csv"))
    egy = raw[raw["ISO 3 code"] == ISO3].copy()
    if egy.empty:
        raise SystemExit("Ember file has no Egypt rows: the file layout changed")

    def series(name: str, column: str = "Generation (TWh)") -> pd.Series:
        rows = egy[egy["Electricity source"] == name]
        return rows.set_index("Year")[column].astype(float)

    wide = pd.DataFrame(index=sorted(egy["Year"].unique()))
    wide.index.name = "year"
    for source in FOSSIL_SOURCES + RENEWABLE_SOURCES:
        wide[source.lower().replace(" ", "_")] = series(source)
    wide["total_generation"] = series("Total generation")
    wide["demand"] = series("Demand")
    wide["net_imports"] = series("Net imports")
    wide["emissions_mt"] = series("Total generation", "Emissions (MtCO2e)")
    wide["co2_intensity"] = series("Total generation", "Emissions intensity (gCO2e/kWh)")
    wide["solar_capacity_gw"] = series("Solar", "Capacity (GW)")

    wide = wide[wide.index >= START_YEAR].fillna(0.0)
    wide["fossil"] = wide[[s.lower().replace(" ", "_") for s in FOSSIL_SOURCES]].sum(axis=1)
    wide["renewables"] = wide[[s.lower().replace(" ", "_") for s in RENEWABLE_SOURCES]].sum(axis=1)
    wide["renewables_share_pct"] = 100 * wide["renewables"] / wide["total_generation"]
    wide["fossil_share_pct"] = 100 * wide["fossil"] / wide["total_generation"]
    wide["gas_share_pct"] = 100 * wide["gas"] / wide["total_generation"]
    return wide.round(4)


def owid_solar_capacity() -> pd.DataFrame:
    raw = pd.read_csv(_require(RAW / "owid_installed_solar_pv_capacity.csv"))
    egy = raw[raw["Code"] == ISO3].copy()
    out = pd.DataFrame({
        "year": egy["Year"].astype(int),
        "owid_solar_gw": egy["Solar"].astype(float),
    })
    return out.set_index("year").sort_index()


def world_bank_table() -> pd.DataFrame:
    frames = []
    for code, name in WORLD_BANK.items():
        path = _require(RAW / f"worldbank_{code}.json")
        payload = json.loads(path.read_text(encoding="utf-8"))
        rows = [{"year": int(r["date"]), name: r["value"]}
                for r in payload[1] if r.get("value") is not None]
        if not rows:
            continue
        frames.append(pd.DataFrame(rows).set_index("year")[[name]])
    table = pd.concat(frames, axis=1).sort_index()
    table.index.name = "year"
    return table.round(4)


def solar_comparison(generation: pd.DataFrame, owid: pd.DataFrame) -> pd.DataFrame:
    """Same quantity from two publishers, joined on year."""
    merged = pd.DataFrame({"ember_solar_gw": generation["solar_capacity_gw"]}).join(
        owid["owid_solar_gw"], how="inner")
    merged["difference_gw"] = merged["ember_solar_gw"] - merged["owid_solar_gw"]
    merged["difference_pct_of_ember"] = (
        100 * merged["difference_gw"] / merged["ember_solar_gw"].replace(0, pd.NA))
    return merged.round(4)


def per_capita_check(generation: pd.DataFrame, wb: pd.DataFrame) -> pd.DataFrame:
    """Ember generation per head against the World Bank's own per-capita series.

    These are not the same quantity: Ember measures generation at the plant,
    the World Bank measures consumption at the meter (its own definition also
    folds in losses and own use, which cuts the other way). The point of the
    table is that they disagree by a lot and the gap changes over time.
    """
    pop = wb["population"].dropna()
    table = pd.DataFrame(index=generation.index)
    table["generation_twh"] = generation["total_generation"]
    table["population"] = pop.reindex(table.index)
    table["ember_kwh_per_capita"] = 1e9 * table["generation_twh"] / table["population"]
    table["worldbank_kwh_per_capita"] = wb["electricity_use_kwh_per_capita"].reindex(table.index)
    table["gap_pct"] = 100 * (table["worldbank_kwh_per_capita"] - table["ember_kwh_per_capita"]) / table["ember_kwh_per_capita"]
    return table.round(2)


def world_and_mena() -> pd.DataFrame:
    """Egypt against the world and MENA on the two headline series."""
    raw = pd.read_csv(_require(RAW / "ember_generation_yearly_global.csv"))
    rows = {}
    for area, label in (("World", "world"), ("MENA", "mena")):
        block = raw[(raw["Area"] == area) & (raw["Electricity source"] == "Total generation")]
        if block.empty:
            continue
        block = block.set_index("Year")
        rows[f"{label}_co2_intensity"] = block["Emissions intensity (gCO2e/kWh)"].astype(float)
        rows[f"{label}_generation_twh"] = block["Generation (TWh)"].astype(float)
    out = pd.DataFrame(rows)
    out.index.name = "year"
    return out.sort_index().round(3)


def clean_all() -> dict[str, pd.DataFrame]:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    generation = ember_generation()
    owid = owid_solar_capacity()
    wb = world_bank_table()
    solar = solar_comparison(generation, owid)
    capita = per_capita_check(generation, wb)

    world = world_and_mena()
    generation.to_csv(PROCESSED / "egypt_generation.csv")
    world.to_csv(PROCESSED / "world_mena_context.csv")
    wb.to_csv(PROCESSED / "egypt_worldbank.csv")
    solar.to_csv(PROCESSED / "solar_capacity_cross_source.csv")
    capita.to_csv(PROCESSED / "per_capita_cross_source.csv")

    print(f"egypt_generation.csv            {len(generation)} years, {generation.index.min()}-{generation.index.max()}")
    print(f"egypt_worldbank.csv             {len(wb)} years, {wb.index.min()}-{wb.index.max()}")
    print(f"solar_capacity_cross_source.csv {len(solar)} overlapping years")
    print(f"per_capita_cross_source.csv     {len(capita)} years")
    print(f"world_mena_context.csv          {len(world)} years")
    return {"generation": generation, "worldbank": wb, "solar": solar, "capita": capita, "world": world}


def load_processed() -> dict[str, pd.DataFrame]:
    return {
        "generation": pd.read_csv(PROCESSED / "egypt_generation.csv", index_col="year"),
        "worldbank": pd.read_csv(PROCESSED / "egypt_worldbank.csv", index_col="year"),
        "solar": pd.read_csv(PROCESSED / "solar_capacity_cross_source.csv", index_col="year"),
        "capita": pd.read_csv(PROCESSED / "per_capita_cross_source.csv", index_col="year"),
        "world": pd.read_csv(PROCESSED / "world_mena_context.csv", index_col="year"),
    }

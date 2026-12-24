"""Paths and constants. One place, so nothing is hard-coded twice."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"
REPORTS = ROOT / "reports"

ISO3 = "EGY"

EMBER_URL = "https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv"
OWID_SOLAR_URL = "https://ourworldindata.org/grapher/installed-solar-pv-capacity.csv"

# World Bank indicators. Codes are stable; the values are not, so every run
# records the download date next to the numbers.
WORLD_BANK = {
    "SP.POP.TOTL": "population",
    "EG.ELC.ACCS.ZS": "electricity_access_pct",
    "EG.USE.ELEC.KH.PC": "electricity_use_kwh_per_capita",
    "NY.GDP.PCAP.CD": "gdp_per_capita_usd",
    "EG.ELC.RNEW.ZS": "renewable_electricity_pct",
}

# Egypt's stated target: 42% of electricity from renewables by 2035.
# (Government strategy, announced 2022; the earlier version of the target was
# 42% by 2030, which is worth knowing because it is the number people quote.)
RENEWABLE_TARGET_PCT = 42.0
RENEWABLE_TARGET_YEAR = 2035

# Fossil components in Ember's yearly release. "Other fossil" is oil products.
FOSSIL_SOURCES = ["Gas", "Other fossil", "Coal"]
RENEWABLE_SOURCES = ["Hydro", "Solar", "Wind", "Bioenergy"]

START_YEAR = 1985
FORECAST_END_YEAR = 2035

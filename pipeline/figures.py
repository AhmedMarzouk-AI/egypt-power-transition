"""Seven figures, each answering one question. Nothing decorative.

Every title is the question, the subtitle carries the answer with a number in
it, and the footnote says which file the numbers came from.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .clean import load_processed
from .config import FIGURES, RENEWABLE_TARGET_PCT, RENEWABLE_TARGET_YEAR
from .style import ACCENT, INK, MUTED, SOURCE_COLORS, WARN, finish, setup

EMBER_NOTE = "Source: Ember yearly electricity data (release downloaded by make data), Egypt."
OWID_NOTE = "Sources: Ember yearly electricity data; Our World in Data installed solar PV capacity."
WB_NOTE = "Sources: Ember yearly electricity data; World Bank API (SP.POP.TOTL, EG.USE.ELEC.KH.PC)."


def fig1_generation_mix(generation: pd.DataFrame) -> None:
    """What actually supplies Egypt's grid, and when did gas take over?"""
    order = ["gas", "other_fossil", "coal", "hydro", "solar", "wind", "bioenergy"]
    labels = {"gas": "Gas", "other_fossil": "Oil products", "coal": "Coal",
              "hydro": "Hydro", "solar": "Solar", "wind": "Wind", "bioenergy": "Bioenergy"}
    present = [c for c in order if c in generation.columns and generation[c].max() > 0.01]

    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.stackplot(generation.index, [generation[c] for c in present],
                 labels=[labels[c] for c in present],
                 colors=[SOURCE_COLORS[labels[c]] for c in present], linewidth=0)
    ax.set_ylabel("Generation (TWh)")
    ax.set_xlim(generation.index.min(), generation.index.max())
    ax.grid(axis="y", alpha=0.6)

    last = generation.index.max()
    share = generation.loc[last, "gas_share_pct"]
    first_gas_majority = generation[generation["gas_share_pct"] > 50].index.min()
    ax.set_title(f"Gas supplies {share:.0f}% of Egypt's electricity in {last}")
    ax.text(0.01, 0.96,
            f"Gas passed 50% of generation in {int(first_gas_majority)}. "
            f"Wind and solar together are {generation.loc[last, 'renewables_share_pct']:.1f}% of generation.",
            transform=ax.transAxes, va="top", fontsize=9.5, color=MUTED)
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.80), ncol=2, fontsize=8.5)
    finish(fig, FIGURES / "fig1_generation_mix.png", EMBER_NOTE)


def fig2_renewable_target(generation: pd.DataFrame) -> None:
    """How far is Egypt from its own 42%-by-2035 target?"""
    years = generation.index
    share = generation["renewables_share_pct"]
    last_year = years.max()
    last_share = share.loc[last_year]
    need = (RENEWABLE_TARGET_PCT - last_share) / (RENEWABLE_TARGET_YEAR - last_year)
    path_years = np.arange(last_year, RENEWABLE_TARGET_YEAR + 1)
    path = last_share + need * (path_years - last_year)

    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.plot(years, share, color=ACCENT, linewidth=2.2, label="Renewables share of generation")
    ax.plot(path_years, path, color=WARN, linewidth=1.6, linestyle="--",
            label=f"Path needed to reach {RENEWABLE_TARGET_PCT:.0f}% in {RENEWABLE_TARGET_YEAR}")
    ax.scatter([last_year], [last_share], color=ACCENT, zorder=5)
    ax.annotate(f"{last_share:.1f}% in {last_year}", (last_year, last_share),
                textcoords="offset points", xytext=(-6, -16), ha="right", fontsize=9, color=INK)
    ax.annotate(f"{RENEWABLE_TARGET_PCT:.0f}% in {RENEWABLE_TARGET_YEAR}",
                (RENEWABLE_TARGET_YEAR, RENEWABLE_TARGET_PCT), textcoords="offset points",
                xytext=(-4, 8), ha="right", fontsize=9, color=WARN)
    ax.set_ylabel("Share of generation (%)")
    ax.set_ylim(0, 46)
    ax.grid(axis="y", alpha=0.6)
    ax.set_title(f"Egypt needs {need:.1f} points a year; the last five averaged "
                 f"{share.diff().tail(5).mean():.1f}")
    ax.legend(loc="upper left", fontsize=9)
    finish(fig, FIGURES / "fig2_renewable_target.png",
           EMBER_NOTE + f" Target: 42% by {RENEWABLE_TARGET_YEAR}, Egypt's announced strategy.")


def fig3_wind_solar(generation: pd.DataFrame) -> None:
    """Is the wind and solar growth real, and how fast is it arriving?"""
    window = generation.loc[2010:]
    x = window.index
    width = 0.38
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(x - width / 2, window["wind"], width, color=SOURCE_COLORS["Wind"], label="Wind")
    ax.bar(x + width / 2, window["solar"], width, color=SOURCE_COLORS["Solar"], label="Solar")
    total = window["wind"] + window["solar"]
    ax.plot(x, total, color=INK, linewidth=1.4, marker="o", markersize=3, label="Wind + solar")
    last = int(x.max())
    ax.annotate(f"{total.loc[last]:.1f} TWh in {last}",
                (last, total.loc[last]), textcoords="offset points", xytext=(-8, 10),
                ha="right", fontsize=9.5, color=INK)
    ax.set_ylabel("Generation (TWh)")
    ax.set_title(f"Wind and solar reached {total.loc[last]:.1f} TWh in {last}, "
                 f"{(total.loc[last] / total.loc[2015] - 1) * 100:.0f}% above 2015")
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(axis="y", alpha=0.6)
    finish(fig, FIGURES / "fig3_wind_solar.png", EMBER_NOTE)


def fig4_carbon_intensity(generation: pd.DataFrame, world: pd.DataFrame) -> None:
    """Has the Egyptian grid decarbonised at all, and how does it compare?"""
    fig, ax = plt.subplots(figsize=(9, 4.3))
    ax.plot(generation.index, generation["co2_intensity"], color=WARN, linewidth=2.2, label="Egypt")
    if "mena_co2_intensity" in world:
        ax.plot(world.index, world["mena_co2_intensity"], color=MUTED, linewidth=1.4,
                linestyle="-.", label="MENA")
    if "world_co2_intensity" in world:
        ax.plot(world.index, world["world_co2_intensity"], color=ACCENT, linewidth=1.4,
                label="World")
    last = generation.index.max()
    egy_now = generation.loc[last, "co2_intensity"]
    egy_2015 = generation.loc[2015, "co2_intensity"]
    ax.scatter([last], [egy_now], color=WARN, zorder=5)
    ax.annotate(f"{egy_now:.0f} g/kWh in {last}", (last, egy_now), textcoords="offset points",
                xytext=(-8, 8), ha="right", fontsize=9.5, color=WARN)
    ax.set_ylabel("CO2 intensity of electricity (gCO2e/kWh)")
    ax.set_title(f"Egypt's grid is {egy_now - egy_2015:+.0f} g/kWh against 2015, "
                 f"while the world fell "
                 f"{world['world_co2_intensity'].loc[last] - world['world_co2_intensity'].loc[2015]:+.0f}")
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(axis="y", alpha=0.6)
    finish(fig, FIGURES / "fig4_carbon_intensity.png",
           EMBER_NOTE + " MENA and World are Ember regional aggregates on the same release.")


def fig5_demand(generation: pd.DataFrame, capita: pd.DataFrame, wb: pd.DataFrame) -> None:
    """Is demand growing because of more people, or more consumption per person?"""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    base = 2000
    left = axes[0]
    demand = generation["demand"] / generation.loc[base, "demand"] * 100
    pop = wb["population"].reindex(demand.index) / wb.loc[base, "population"] * 100
    left.plot(demand.index, demand, color=ACCENT, linewidth=2, label="Electricity demand")
    left.plot(pop.index, pop, color=MUTED, linewidth=1.8, linestyle="--", label="Population")
    left.axhline(100, color="#c8ccd2", linewidth=0.8)
    left.set_ylabel(f"Index, {base} = 100")
    left.set_title("Demand has outrun population")
    left.legend(loc="upper left", fontsize=9)
    left.grid(axis="y", alpha=0.6)

    right = axes[1]
    both = capita.dropna(subset=["ember_kwh_per_capita", "worldbank_kwh_per_capita"])
    right.plot(both.index, both["ember_kwh_per_capita"], color=ACCENT, linewidth=2,
               label="From Ember generation")
    right.plot(both.index, both["worldbank_kwh_per_capita"], color=WARN, linewidth=2,
               linestyle="--", label="World Bank consumption")
    right.set_ylabel("kWh per person per year")
    right.set_title("Two publishers, two answers")
    right.legend(loc="upper left", fontsize=9)
    right.grid(axis="y", alpha=0.6)

    fig.suptitle(f"Demand is up {demand.iloc[-1] - 100:.0f}% since {base} while population is up "
                 f"{pop.iloc[-1] - 100:.0f}%", x=0.005, ha="left", fontsize=12.5, weight="600")
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    finish(fig, FIGURES / "fig5_demand_drivers.png", WB_NOTE)


def fig6_source_conflict(solar: pd.DataFrame, capita: pd.DataFrame) -> None:
    """Where do the sources disagree, and by how much?"""
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    left = axes[0]
    left.plot(solar.index, solar["ember_solar_gw"], color=ACCENT, linewidth=2, marker="o",
              markersize=3, label="Ember")
    left.plot(solar.index, solar["owid_solar_gw"], color=WARN, linewidth=2, linestyle="--",
              marker="s", markersize=3, label="OWID")
    left.set_ylabel("Installed solar PV capacity (GW)")
    left.set_title("Same capacity, but OWID is built on Ember")
    left.legend(loc="upper left", fontsize=9)
    left.grid(axis="y", alpha=0.6)

    right = axes[1]
    gap = capita.dropna(subset=["gap_pct"])
    colors = [ACCENT if v >= 0 else WARN for v in gap["gap_pct"]]
    right.bar(gap.index, gap["gap_pct"], color=colors)
    right.axhline(0, color="#c8ccd2", linewidth=0.8)
    right.set_ylabel("World Bank minus Ember (%)")
    right.set_title("Consumption per head versus generation per head")
    right.grid(axis="y", alpha=0.6)

    fig.suptitle("Where the sources agree, and where they actually differ",
                 x=0.005, ha="left", fontsize=12.5, weight="600")
    fig.tight_layout(rect=(0, 0, 1, 0.90))
    finish(fig, FIGURES / "fig6_source_conflict.png", OWID_NOTE + " " + WB_NOTE)


def fig7_forecast(generation: pd.DataFrame, forecast: pd.DataFrame) -> None:
    """What does the next decade look like, and how wrong has this method been?"""
    fig, ax = plt.subplots(figsize=(9, 4.4))
    history = generation["renewables_share_pct"]
    ax.plot(history.index, history, color=INK, linewidth=2, label="Renewables share, actual")
    joined = pd.concat([pd.Series([history.iloc[-1]], index=[history.index[-1]]), forecast["point"]])
    ax.fill_between(forecast.index, forecast["lower"], forecast["upper"], color=ACCENT,
                    alpha=0.18, label="Backtest error band (95%)")
    ax.plot(joined.index, joined.values, color=ACCENT, linewidth=2, linestyle="--",
            label="Forecast (drift, backtested)")
    ax.axhline(RENEWABLE_TARGET_PCT, color=WARN, linewidth=1.2, linestyle=":",
               label=f"{RENEWABLE_TARGET_PCT:.0f}% target")
    last = int(history.index.max())
    ax.annotate(f"{history.iloc[-1]:.1f}% in {last}", (last, history.iloc[-1]),
                textcoords="offset points", xytext=(-40, -26), ha="right", fontsize=9, color=INK)
    ax.set_ylim(0, 46)
    ax.set_ylabel("Share of generation (%)")
    ax.set_title(f"Even the optimistic end of the band misses {RENEWABLE_TARGET_PCT:.0f}% by "
                 f"{RENEWABLE_TARGET_YEAR}" if forecast["upper"].iloc[-1] < RENEWABLE_TARGET_PCT
                 else f"The band reaches {RENEWABLE_TARGET_PCT:.0f}% by {forecast['upper'].index.max()}")
    ax.legend(loc="lower right", fontsize=9)
    ax.grid(axis="y", alpha=0.6)
    finish(fig, FIGURES / "fig7_renewables_forecast.png",
           EMBER_NOTE + " Forecast and band come from the backtest in reports/forecast.md.")


def build_all() -> None:
    setup()
    FIGURES.mkdir(parents=True, exist_ok=True)
    data = load_processed()
    generation, wb = data["generation"], data["worldbank"]
    print("figures:")
    fig1_generation_mix(generation)
    fig2_renewable_target(generation)
    fig3_wind_solar(generation)
    fig4_carbon_intensity(generation, data["world"])
    fig5_demand(generation, data["capita"], wb)
    fig6_source_conflict(data["solar"], data["capita"])
    forecast_file = FIGURES.parent / "data" / "processed" / "forecast.csv"
    if forecast_file.exists():
        forecast = pd.read_csv(forecast_file, index_col="year")
        forecast.attrs["model"] = "trend, backtested"
        fig7_forecast(generation, forecast)
    else:
        print("  skipping fig7: run `make forecast` first")

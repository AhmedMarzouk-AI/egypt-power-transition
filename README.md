# Egypt's power transition, in numbers

A reproducible analysis of where Egypt's electricity comes from, how far it is from its own renewable target, and what the next decade looks like if nothing changes. Built on Ember's yearly electricity data, the World Bank's Egypt indicators and Our World in Data's solar capacity series.

Every number and every chart here is produced by `make all`. Nothing is typed by hand: `reports/findings.md` is generated from the same tables the figures are drawn from, so the prose and the pictures cannot drift apart.

## The three things this found

**1. Gas still runs the grid, and the renewables share has only just turned.** Egypt generated 241.6 TWh in 2025. Gas supplied 184.4 TWh (76.3%), oil products 23.9 TWh, hydro 14.8 TWh, wind 9.9 TWh and solar 8.5 TWh. Renewables together were 13.8% of generation, up from 12.0% in 2024, the first real move after a decade of decline from 22% in 1995.

![Egypt's generation mix](figures/fig1_generation_mix.png)

**2. The 42%-by-2035 target needs 2.8 points a year. The last five years delivered 0.3.** From 13.8% in 2025, reaching 42% in 2035 requires 2.82 percentage points a year. The five years to 2025 averaged 0.27. The gap is not a rounding error, it is a different order of magnitude.

![Renewables share against the target](figures/fig2_renewable_target.png)

**3. The grid has decarbonised, slowly, and less than the world.** Egypt's electricity emitted 559 gCO2e/kWh in 2025, down 33 g/kWh from 2015. Over the same decade the world average fell 75 g/kWh and MENA fell 43. Egypt is moving in the right direction at roughly half the world's speed.

![Carbon intensity](figures/fig4_carbon_intensity.png)

Wind and solar are the only part of the mix that is growing: 18.5 TWh in 2025 against 3.0 TWh in 2015, with solar tripling since 2020.

![Wind and solar](figures/fig3_wind_solar.png)

## Demand, and why it matters more than the mix

Demand reached 240.2 TWh in 2025, up 228% since 2000 while the population grew 62%. Most of the growth is more consumption per person, not more people, which is why a generation mix that barely changes keeps producing more emissions every year.

![Demand drivers](figures/fig5_demand_drivers.png)

## The forecast, with its error stated

Two annual targets, three models, one honest test. Rolling-origin backtest: train up to year Y, forecast Y+1 to Y+5, repeat for every Y that leaves ten years of training. No future value ever enters a training window.

| Target | Chosen model | Mean MAPE, horizons 1-5 | Seasonal-naive baseline |
|---|---|---|---|
| Renewables share of generation | drift | **14.78%** | 15.48% |
| Total demand | drift | **5.36%** | 14.17% |

The renewables share forecast for 2035 is **19.7%, with a backtest-derived 95% band of 13.1% to 26.4%**. Even the top of the band misses the 42% target by a wide margin. Demand is the series this method actually forecasts well: 5.4% error against 14.2% for doing nothing.

| Year | Renewables share | Band |
|---|---|---|
| 2027 | 15.0% | 11.9 - 18.0 |
| 2030 | 16.8% | 10.1 - 23.4 |
| 2035 | 19.7% | 13.1 - 26.4 |

![Forecast](figures/fig7_renewables_forecast.png)

The band is the empirical backtest error at each horizon, not a guess. It also does not know about policy: the government's programme of new solar and wind would sit outside any trend model, and that is the one thing that could break this forecast upward. The full error table for all three models at all five horizons is in [`reports/forecast.md`](reports/forecast.md).

## Where the data is patchy, and where the sources disagree

This is the part most analyses leave out, so it gets its own generated report: [`reports/data-quality.md`](reports/data-quality.md). The three that matter:

- **The World Bank's renewable electricity share stops in 2021**, four years behind Ember. Any comparison has to use the overlapping years only, and the 12.2% it reports for 2021 is not a statement about today.
- **Two publishers, two answers on consumption per head.** In 2024 the World Bank reports 1,555 kWh per person; Ember's generation divided by the World Bank's own population gives 2,039 kWh for the same year, a 24% gap. Different definitions (metered consumption versus generation at the plant), not a data error, and the gap moves year to year.
- **The solar capacity series agree exactly, and that is not corroboration.** Ember says 3.27 GW for 2025 and OWID says 3.27 GW, because OWID's capacity series is built from Ember's. The check confirms the pipeline reads both correctly and nothing more.

![Source comparison](figures/fig6_source_conflict.png)

One more: the World Bank API returns HTTP 502 for `per_page=200` on some indicators. The pipeline asks for 100 and retries four times with backoff, which is why it survives a run where the first request fails.

## Reproduce it

```bash
git clone https://github.com/AhmedMarzouk-AI/egypt-power-transition.git
cd egypt-power-transition
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

make all          # fetch -> clean -> quality -> forecast -> figures -> report
make test         # 13 tests: unit sums, share arithmetic, no-leak backtest, manifest hashes
```

`make all` takes about 30 seconds and needs no API key. Individual stages: `make data`, `make quality`, `make forecast`, `make figures`, `make report`.

**Nothing downstream touches the network.** `make data` downloads four files into `data/raw/` and writes `data/raw/manifest.json` with the URL, byte size, sha256 and fetch time for each. Every later stage reads only those files, so a run reproduces a year from now even after Ember revises its release, and `make test` re-checks the hashes. Raw downloads are gitignored (16 MB); the cleaned tables, figures and reports are committed.

| Stage | Reads | Writes |
|---|---|---|
| `fetch` | the network | `data/raw/*` + manifest |
| `clean` | `data/raw` | `data/processed/*.csv` |
| `quality` | `data/processed` | `data/processed/quality.json`, `reports/data-quality.md` |
| `forecast` | `data/processed` | `forecast.csv`, `backtest_summary.csv`, `reports/forecast.md` |
| `figures` | `data/processed` | `figures/*.png` |
| `report` | everything | `reports/findings.md` |

## Method notes

- **Renewables** means hydro + solar + wind + bioenergy, Ember's definition. The World Bank's renewable share uses a different base and is never mixed with it.
- **Egypt's "other fossil" is oil products.** Coal has been zero in every year of the series.
- **Missing years stay missing.** Nothing is interpolated in the cleaned tables, so a gap in a chart is a gap in the data.
- **The seasonal-naive baseline for annual data is last year's value carried forward**, which is what the drift and trend models have to beat to be worth anything.
- **No heavy modelling, on purpose.** pandas, numpy and matplotlib only, so the whole thing runs on 1 vCPU and 1 GB of RAM in under a minute.

## What this analysis does not do

- It does not model capacity additions plant by plant, so it cannot tell you when the 42% target becomes unreachable, only that the current trend does not reach it.
- It does not use IEA or the Egyptian national utility's own statistics, which would be the authoritative source for consumption and losses. Ember and the World Bank are the two that are openly downloadable.
- Five years is the limit of the backtest. The 2035 numbers are an extrapolation of an extrapolation and should be read as a direction.

## Layout

```
pipeline/
  fetch.py     downloads the raw files, records sha256, retries the flaky API
  clean.py     raw -> three tidy tables, with the choices written down
  quality.py   coverage, stale series, cross-source gaps
  forecast.py  three models, rolling-origin backtest, empirical error band
  figures.py   seven figures, each answering one question
  report.py    findings.md, generated from the tables
tests/         13 tests, including a no-leak check on the backtest
reports/       data-quality.md, forecast.md, findings.md (all generated)
figures/       the seven charts in this README
data/processed cleaned tables and the forecast
```

Data: Ember yearly electricity data, World Bank API, Our World in Data. Analysis and code: mine. MIT licensed.

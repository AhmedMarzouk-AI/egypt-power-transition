# Forecast and backtest

Targets are annual series from `data/processed/egypt_generation.csv`. Every number below is produced by `make forecast`; none is typed by hand.

## Backtest errors by horizon

| target | model | horizon | n | MAE | RMSE | MAPE % |
|---|---|---|---|---|---|---|
| demand | drift | 1 | 31 | 2.84 | 3.67 | 2.13 |
| demand | drift | 2 | 30 | 4.63 | 5.59 | 3.66 |
| demand | drift | 3 | 29 | 6.38 | 7.59 | 5.19 |
| demand | drift | 4 | 28 | 8.75 | 10.08 | 7.02 |
| demand | drift | 5 | 27 | 11.09 | 12.36 | 8.81 |
| demand | naive | 1 | 31 | 6.30 | 7.07 | 5.05 |
| demand | naive | 2 | 30 | 12.65 | 13.42 | 9.88 |
| demand | naive | 3 | 29 | 18.81 | 19.63 | 14.38 |
| demand | naive | 4 | 28 | 25.17 | 26.05 | 18.72 |
| demand | naive | 5 | 27 | 31.59 | 32.39 | 22.84 |
| demand | trend | 1 | 31 | 5.97 | 7.15 | 5.07 |
| demand | trend | 2 | 30 | 8.01 | 9.40 | 6.74 |
| demand | trend | 3 | 29 | 10.19 | 11.84 | 8.52 |
| demand | trend | 4 | 28 | 12.56 | 14.51 | 10.35 |
| demand | trend | 5 | 27 | 15.49 | 17.35 | 12.35 |
| renewables_share_pct | drift | 1 | 31 | 0.68 | 0.89 | 5.35 |
| renewables_share_pct | drift | 2 | 30 | 1.18 | 1.56 | 9.63 |
| renewables_share_pct | drift | 3 | 29 | 1.69 | 2.20 | 14.03 |
| renewables_share_pct | drift | 4 | 28 | 2.31 | 2.80 | 19.61 |
| renewables_share_pct | drift | 5 | 27 | 2.93 | 3.40 | 25.26 |
| renewables_share_pct | naive | 1 | 31 | 0.73 | 0.98 | 5.63 |
| renewables_share_pct | naive | 2 | 30 | 1.31 | 1.71 | 10.28 |
| renewables_share_pct | naive | 3 | 29 | 1.90 | 2.37 | 15.09 |
| renewables_share_pct | naive | 4 | 28 | 2.51 | 2.98 | 20.39 |
| renewables_share_pct | naive | 5 | 27 | 3.13 | 3.57 | 26.02 |
| renewables_share_pct | trend | 1 | 31 | 1.71 | 2.00 | 13.92 |
| renewables_share_pct | trend | 2 | 30 | 2.17 | 2.54 | 18.19 |
| renewables_share_pct | trend | 3 | 29 | 2.64 | 3.10 | 22.63 |
| renewables_share_pct | trend | 4 | 28 | 3.14 | 3.68 | 27.22 |
| renewables_share_pct | trend | 5 | 27 | 3.69 | 4.29 | 32.27 |

## Chosen model

- **renewables_share_pct**: `drift`, mean MAPE 14.78% across horizons 1-5 (naive baseline: 15.48%).
- **demand**: `drift`, mean MAPE 5.36% across horizons 1-5 (naive baseline: 14.17%).

## The projection

Renewables share was 13.8% in 2025. By 2035 the drift model puts it at 19.7%, with a backtest-derived 95% band of 13.1% to 26.4%.

- 2027: 15.0% (11.9 to 18.0)
- 2030: 16.8% (10.1 to 23.4)
- 2035: 19.7% (13.1 to 26.4)

## What the band does not cover

- A policy step change, such as the 10 GW of solar and wind in the government's programme arriving on schedule, is outside any trend model.
- Ember revises historical years between releases, so the training series itself is not fixed.
- Five years is the limit of the backtest: beyond 2030 the band is an extrapolation of an extrapolation and should be read as a direction, not a number.

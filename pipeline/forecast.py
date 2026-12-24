"""A five-year projection with an honest error, measured by backtest.

Method, stated before any number:
  * two targets, annual: the renewables share of generation, and total demand;
  * three models, all simple enough to defend on a whiteboard:
      naive   - last observed value carried forward (the seasonal-naive
                baseline for annual data, where the season is the year);
      drift   - last value plus the average annual change of the last 10 years;
      trend   - ordinary least squares on the last 15 years;
  * rolling-origin backtest: train on everything up to year Y, forecast
    Y+1 .. Y+5, repeat for every Y that leaves at least 10 years of training.
    No future value ever enters a training window;
  * the model with the lowest mean absolute percentage error across horizons
    is the one used for the published forecast, and the band is +/- 1.96 times
    the backtest root-mean-square error at that horizon. The band is therefore
    an empirical one, not a guess.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .clean import load_processed
from .config import FORECAST_END_YEAR, PROCESSED, REPORTS

HORIZONS = (1, 2, 3, 4, 5)
MIN_TRAIN_YEARS = 10


def naive(train: pd.Series, horizon: int) -> np.ndarray:
    return np.full(horizon, train.iloc[-1], dtype=float)


def drift(train: pd.Series, horizon: int) -> np.ndarray:
    recent = train.tail(10)
    slope = (recent.iloc[-1] - recent.iloc[0]) / (recent.index[-1] - recent.index[0])
    steps = np.arange(1, horizon + 1)
    return train.iloc[-1] + slope * steps


def trend(train: pd.Series, horizon: int) -> np.ndarray:
    recent = train.tail(15)
    x = recent.index.to_numpy(dtype=float)
    y = recent.to_numpy(dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    future = np.arange(x[-1] + 1, x[-1] + horizon + 1)
    return slope * future + intercept


MODELS = {"naive": naive, "drift": drift, "trend": trend}


def backtest(series: pd.Series) -> pd.DataFrame:
    """Rolling-origin errors per model per horizon. Returns long-form rows."""
    rows = []
    last = int(series.index.max())
    for origin in range(int(series.index.min()) + MIN_TRAIN_YEARS - 1, last):
        train = series.loc[:origin]
        if len(train) < MIN_TRAIN_YEARS:
            continue
        for name, model in MODELS.items():
            preds = model(train, max(HORIZONS))
            for horizon in HORIZONS:
                target_year = origin + horizon
                if target_year > last:
                    continue
                actual = float(series.loc[target_year])
                predicted = float(preds[horizon - 1])
                rows.append({
                    "target": series.name, "model": name, "horizon": horizon,
                    "origin": origin, "year": target_year,
                    "actual": actual, "predicted": predicted,
                    "error": predicted - actual,
                    "abs_pct_error": abs(predicted - actual) / actual * 100 if actual else np.nan,
                })
    return pd.DataFrame(rows)


def summarise(bt: pd.DataFrame) -> pd.DataFrame:
    grouped = bt.groupby(["target", "model", "horizon"]).agg(
        n=("error", "size"),
        mae=("error", lambda e: float(np.mean(np.abs(e)))),
        rmse=("error", lambda e: float(np.sqrt(np.mean(np.square(e))))),
        mape=("abs_pct_error", "mean"),
    ).reset_index()
    return grouped.round(3)


def pick_model(summary: pd.DataFrame, target: str) -> str:
    block = summary[summary["target"] == target]
    return str(block.groupby("model")["mape"].mean().idxmin())


def project(series: pd.Series, model_name: str, summary: pd.DataFrame,
            end_year: int = FORECAST_END_YEAR) -> pd.DataFrame:
    horizon = end_year - int(series.index.max())
    preds = MODELS[model_name](series, horizon)
    block = summary[(summary["target"] == series.name) & (summary["model"] == model_name)]
    rmse_by_h = dict(zip(block["horizon"], block["rmse"]))
    fallback = float(block["rmse"].max()) if not block.empty else 0.0
    years = np.arange(int(series.index.max()) + 1, end_year + 1)
    band = np.array([1.96 * rmse_by_h.get(int(h), fallback) for h in range(1, len(years) + 1)])
    point = np.clip(preds, 0, 100) if series.name == "renewables_share_pct" else preds
    return pd.DataFrame({"year": years, "point": point.round(2),
                         "lower": (point - band).round(2),
                         "upper": (point + band).round(2)}).set_index("year")


def run() -> dict:
    data = load_processed()
    generation = data["generation"]
    targets = {
        "renewables_share_pct": generation["renewables_share_pct"].astype(float),
        "demand": generation["demand"].astype(float),
    }
    for name, series in targets.items():
        series.name = name

    backtests = pd.concat([backtest(s) for s in targets.values()], ignore_index=True)
    summary = summarise(backtests)
    backtests.to_csv(PROCESSED / "backtest_errors.csv", index=False)
    summary.to_csv(PROCESSED / "backtest_summary.csv", index=False)

    chosen = {name: pick_model(summary, name) for name in targets}
    forecast = project(targets["renewables_share_pct"], chosen["renewables_share_pct"], summary)
    forecast.to_csv(PROCESSED / "forecast.csv")
    demand_forecast = project(targets["demand"], chosen["demand"], summary)
    demand_forecast.to_csv(PROCESSED / "forecast_demand.csv")

    lines = ["# Forecast and backtest", "",
             "Targets are annual series from `data/processed/egypt_generation.csv`. "
             "Every number below is produced by `make forecast`; none is typed by hand.", "",
             "## Backtest errors by horizon", "",
             "| target | model | horizon | n | MAE | RMSE | MAPE % |",
             "|---|---|---|---|---|---|---|"]
    for _, row in summary.iterrows():
        lines.append(f"| {row['target']} | {row['model']} | {int(row['horizon'])} | {int(row['n'])} | "
                     f"{row['mae']:.2f} | {row['rmse']:.2f} | {row['mape']:.2f} |")

    lines += ["", "## Chosen model", ""]
    for name, model in chosen.items():
        block = summary[(summary["target"] == name) & (summary["model"] == model)]
        lines.append(f"- **{name}**: `{model}`, mean MAPE {block['mape'].mean():.2f}% across horizons "
                     f"1-5 (naive baseline: "
                     f"{summary[(summary['target'] == name) & (summary['model'] == 'naive')]['mape'].mean():.2f}%).")

    last_actual = float(targets["renewables_share_pct"].iloc[-1])
    final = forecast.iloc[-1]
    lines += ["", "## The projection", "",
              f"Renewables share was {last_actual:.1f}% in {targets['renewables_share_pct'].index.max()}. "
              f"By {FORECAST_END_YEAR} the {chosen['renewables_share_pct']} model puts it at "
              f"{final['point']:.1f}%, with a backtest-derived 95% band of "
              f"{final['lower']:.1f}% to {final['upper']:.1f}%.", ""]
    for year in (2027, 2030, 2035):
        if year in forecast.index:
            row = forecast.loc[year]
            lines.append(f"- {year}: {row['point']:.1f}% ({row['lower']:.1f} to {row['upper']:.1f})")
    lines += ["", "## What the band does not cover", "",
              "- A policy step change, such as the 10 GW of solar and wind in the "
              "government's programme arriving on schedule, is outside any trend model.",
              "- Ember revises historical years between releases, so the training "
              "series itself is not fixed.",
              "- Five years is the limit of the backtest: beyond 2030 the band is "
              "an extrapolation of an extrapolation and should be read as a direction, "
              "not a number."]
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "forecast.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"backtest rows: {len(backtests)}, chosen models: {chosen}")
    print(f"  2035 renewables share: {final['point']:.1f}% ({final['lower']:.1f} to {final['upper']:.1f})")
    return {"summary": summary, "chosen": chosen, "forecast": forecast}

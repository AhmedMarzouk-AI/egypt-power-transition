import numpy as np
import pandas as pd

from pipeline.forecast import MODELS, backtest, project, summarise


def series(values, start=2000, name="renewables_share_pct"):
    s = pd.Series(values, index=pd.Index(range(start, start + len(values)), name="year"), dtype=float)
    s.name = name
    return s


def test_backtest_never_trains_on_the_future():
    s = series(np.linspace(5, 20, 25))
    bt = backtest(s)
    assert not bt.empty
    assert (bt["origin"] < bt["year"]).all(), "a forecast year must come after its training cutoff"
    assert (bt["horizon"] == bt["year"] - bt["origin"]).all()


def test_a_straight_line_is_forecast_almost_exactly():
    s = series(np.arange(1, 26, dtype=float))
    bt = backtest(s)
    summary = summarise(bt)
    trend_h1 = summary[(summary["model"] == "trend") & (summary["horizon"] == 1)]["mae"].iloc[0]
    assert trend_h1 < 0.01


def test_naive_is_the_do_nothing_baseline():
    s = series([10.0] * 12 + [20.0])
    out = MODELS["naive"](s, 3)
    assert list(out) == [20.0, 20.0, 20.0]


def test_band_widens_with_the_horizon():
    s = series(np.linspace(5, 20, 25))
    summary = summarise(backtest(s))
    forecast = project(s, "drift", summary, end_year=2030)
    width = forecast["upper"] - forecast["lower"]
    assert (width.diff().dropna() >= 0).all()


def test_share_forecast_stays_inside_zero_to_hundred():
    s = series(np.linspace(90, 99, 25))
    summary = summarise(backtest(s))
    forecast = project(s, "trend", summary, end_year=2035)
    assert forecast["point"].between(0, 100).all()

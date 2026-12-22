import pandas as pd
import pytest

from strategy import InsufficientDataError, Signal, analyze, decide_signal


def make_closes(values):
    return pd.Series(values, index=pd.date_range("2026-01-01", periods=len(values)), dtype=float)


@pytest.mark.parametrize(
    ("averages", "expected"),
    [
        ((3, 2, 1), Signal.BUY),
        ((1, 2, 3), Signal.SELL),
        ((2, 3, 1), Signal.SELL),
        ((3, 1, 2), Signal.WATCH),
        ((2, 2, 2), Signal.WATCH),
    ],
)
def test_decide_signal(averages, expected):
    assert decide_signal(*averages) == expected


def test_analyze_uses_5_14_21_windows():
    result = analyze(make_closes(range(1, 31)))
    assert (result.sma_short, result.sma_medium, result.sma_long) == (28.0, 23.5, 20.0)
    assert result.price == 30.0
    assert result.signal == Signal.BUY


def test_analyze_requires_21_closes():
    analyze(make_closes(range(21)))
    with pytest.raises(InsufficientDataError):
        analyze(make_closes(range(20)))

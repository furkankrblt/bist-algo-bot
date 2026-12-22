import pandas as pd
import pytest

import backtest
from strategy import Signal, decide_signal, decide_signal_strict_sell


def make_prices(closes, opens=None):
    index = pd.date_range("2026-01-01", periods=len(closes))
    return pd.DataFrame({"Open": opens or closes, "Close": closes}, index=index, dtype=float)


def test_buy_and_hold_enters_at_first_open_after_warmup():
    closes = [100.0] * 21 + [110.0, 120.0]
    opens = [100.0] * 21 + [105.0, 115.0]
    result = backtest.run_backtest(make_prices(closes, opens), backtest.always_buy, 0)
    assert result.total_return == pytest.approx(120 / 105 - 1)
    assert result.trade_count == 1
    assert result.exposure == 1


def test_cost_is_charged_on_both_sides():
    result = backtest.run_backtest(make_prices([100.0] * 30), backtest.always_buy, 0.01)
    assert result.total_return == pytest.approx(0.99**2 - 1)


def test_signal_is_executed_on_the_next_open():
    signals = iter([Signal.BUY, Signal.SELL, Signal.WATCH])
    closes = [100.0] * 21 + [1.0, 1.0, 1.0]
    opens = [100.0] * 21 + [50.0, 75.0, 999.0]
    result = backtest.run_backtest(make_prices(closes, opens), lambda *averages: next(signals), 0)
    assert result.total_return == pytest.approx(0.5)
    assert result.win_rate == 1


def test_future_prices_do_not_change_past_signals():
    seen = []

    def record(*averages):
        seen.append(averages)
        return Signal.WATCH

    closes = [float(value) for value in range(1, 41)]
    backtest.run_backtest(make_prices(closes), record, 0)
    first_run = seen.copy()
    seen.clear()
    backtest.run_backtest(make_prices(closes[:-1] + [9999.0]), record, 0)
    assert seen == first_run


def test_max_drawdown():
    assert backtest.calculate_max_drawdown([1.2, 0.6, 1.5]) == pytest.approx(-0.5)


def test_strict_rule_waits_for_full_reversal():
    assert decide_signal(2, 3, 1) == Signal.SELL
    assert decide_signal_strict_sell(2, 3, 1) == Signal.WATCH
    assert decide_signal_strict_sell(1, 2, 3) == Signal.SELL


def test_suspicious_change_is_reported():
    assert backtest.find_suspicious_dates(make_prices([100.0, 101.0, 50.0])) == ["03.01.2026"]

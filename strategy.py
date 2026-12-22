from dataclasses import dataclass
from datetime import date
from enum import Enum

SHORT_WINDOW = 5
MEDIUM_WINDOW = 14
LONG_WINDOW = 21


class InsufficientDataError(Exception):
    pass


class Signal(Enum):
    BUY = "buy"
    SELL = "sell"
    WATCH = "watch"


@dataclass(frozen=True)
class Analysis:
    price: float
    sma_short: float
    sma_medium: float
    sma_long: float
    signal: Signal
    data_date: date


def decide_signal(sma_short, sma_medium, sma_long):
    if sma_short > sma_medium > sma_long:
        return Signal.BUY
    if sma_short < sma_medium:
        return Signal.SELL
    return Signal.WATCH


def decide_signal_strict_sell(sma_short, sma_medium, sma_long):
    if sma_short > sma_medium > sma_long:
        return Signal.BUY
    if sma_short < sma_medium < sma_long:
        return Signal.SELL
    return Signal.WATCH


def analyze(closes):
    if len(closes) < LONG_WINDOW:
        raise InsufficientDataError(f"{len(closes)} closes, {LONG_WINDOW} required")
    sma_short = float(closes.tail(SHORT_WINDOW).mean())
    sma_medium = float(closes.tail(MEDIUM_WINDOW).mean())
    sma_long = float(closes.tail(LONG_WINDOW).mean())
    return Analysis(
        price=float(closes.iloc[-1]),
        sma_short=sma_short,
        sma_medium=sma_medium,
        sma_long=sma_long,
        signal=decide_signal(sma_short, sma_medium, sma_long),
        data_date=closes.index[-1].date(),
    )

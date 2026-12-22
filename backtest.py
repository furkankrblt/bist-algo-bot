import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

import data_fetcher
from main import load_symbols
from strategy import (
    LONG_WINDOW,
    MEDIUM_WINDOW,
    SHORT_WINDOW,
    Signal,
    decide_signal,
    decide_signal_strict_sell,
)

RESULTS_PATH = Path(__file__).resolve().parent / "data" / "backtest_results.csv"
MIN_BARS = 120
SUSPICIOUS_DAILY_CHANGE = 0.25
CURRENT = "Mevcut kural"
STRICT = "Sıkı SAT"
BUY_AND_HOLD = "Al-tut"


def always_buy(sma_short, sma_medium, sma_long):
    return Signal.BUY


RULES = {
    CURRENT: decide_signal,
    STRICT: decide_signal_strict_sell,
    BUY_AND_HOLD: always_buy,
}


@dataclass(frozen=True)
class BacktestResult:
    total_return: float
    max_drawdown: float
    trade_count: int
    win_rate: float
    exposure: float


def calculate_max_drawdown(equity):
    values = pd.Series([1.0, *equity])
    return float((values / values.cummax() - 1).min())


def run_backtest(prices, rule, cost):
    closes = prices["Close"]
    averages = list(
        zip(*(closes.rolling(window).mean() for window in (SHORT_WINDOW, MEDIUM_WINDOW, LONG_WINDOW)))
    )
    opens = prices["Open"].tolist()
    closes = closes.tolist()
    cash = 1.0
    shares = 0.0
    entry_value = 0.0
    days_held = 0
    equity = []
    trade_returns = []

    for day in range(LONG_WINDOW, len(closes)):
        signal = rule(*averages[day - 1])
        if signal == Signal.BUY and shares == 0:
            entry_value = cash
            shares = cash * (1 - cost) / opens[day]
            cash = 0.0
        elif signal == Signal.SELL and shares > 0:
            cash = shares * opens[day] * (1 - cost)
            trade_returns.append(cash / entry_value - 1)
            shares = 0.0
        days_held += shares > 0
        equity.append(cash + shares * closes[day])

    if shares > 0:
        cash = shares * closes[-1] * (1 - cost)
        trade_returns.append(cash / entry_value - 1)
        equity[-1] = cash

    wins = sum(value > 0 for value in trade_returns)
    return BacktestResult(
        total_return=cash - 1,
        max_drawdown=calculate_max_drawdown(equity),
        trade_count=len(trade_returns),
        win_rate=wins / len(trade_returns) if trade_returns else 0.0,
        exposure=days_held / len(equity),
    )


def find_suspicious_dates(prices):
    changes = prices["Close"].pct_change().abs()
    return [item.strftime("%d.%m.%Y") for item in changes[changes > SUSPICIOUS_DAILY_CHANGE].index]


def backtest_symbols(symbols, period, cost):
    rows = []
    skipped = {}
    suspicious = {}
    for symbol in symbols:
        name = symbol.removesuffix(".IS")
        print(f"{name} test ediliyor...")
        try:
            prices = data_fetcher.fetch_prices(symbol, period)
        except data_fetcher.DataUnavailableError:
            skipped[name] = "veri alınamadı"
            continue
        if len(prices) < MIN_BARS:
            skipped[name] = f"geçmişi kısa ({len(prices)} gün, en az {MIN_BARS} gerekli)"
            continue
        dates = find_suspicious_dates(prices)
        if dates:
            suspicious[name] = dates
        for rule_name, rule in RULES.items():
            result = run_backtest(prices, rule, cost)
            rows.append(
                {
                    "Hisse": name,
                    "Yaklaşım": rule_name,
                    "Başlangıç": prices.index[LONG_WINDOW].strftime("%d.%m.%Y"),
                    "Bitiş": prices.index[-1].strftime("%d.%m.%Y"),
                    "Gün": len(prices) - LONG_WINDOW,
                    "Getiri %": round(result.total_return * 100, 2),
                    "En büyük düşüş %": round(result.max_drawdown * 100, 2),
                    "İşlem": result.trade_count,
                    "Kazançlı işlem %": round(result.win_rate * 100, 1),
                    "Hissede geçen süre %": round(result.exposure * 100, 1),
                    "Şüpheli veri": ", ".join(dates),
                }
            )
    return pd.DataFrame(rows), skipped, suspicious


def print_summary(results):
    returns = results.pivot(index="Hisse", columns="Yaklaşım", values="Getiri %")[list(RULES)]
    print("\nGETİRİ (%)")
    print(returns.to_string())

    groups = results.groupby("Yaklaşım", sort=False)
    summary = pd.DataFrame(
        {
            "Medyan getiri %": groups["Getiri %"].median(),
            "Ortalama getiri %": groups["Getiri %"].mean(),
            "Medyan düşüş %": groups["En büyük düşüş %"].median(),
            "Ortalama işlem": groups["İşlem"].mean(),
        }
    )
    print("\nÖZET")
    print(summary.round(1).to_string())

    total = len(returns)
    print(f"\nMevcut kural al-tut'u geçti: {(returns[CURRENT] > returns[BUY_AND_HOLD]).sum()}/{total} hisse")
    print(f"Sıkı SAT al-tut'u geçti: {(returns[STRICT] > returns[BUY_AND_HOLD]).sum()}/{total} hisse")
    print(f"Sıkı SAT mevcut kuralı geçti: {(returns[STRICT] > returns[CURRENT]).sum()}/{total} hisse")


def parse_cost(text):
    value = float(text)
    if not 0 <= value < 1:
        raise argparse.ArgumentTypeError("0 ile 1 arasında olmalı (ör. 0.002 = %0,2)")
    return value


def parse_arguments():
    parser = argparse.ArgumentParser(description="Stratejiyi geçmiş veride dener.")
    parser.add_argument("--period", default="5y", choices=["1y", "2y", "3y", "5y", "10y", "max"], help="geçmiş veri süresi")
    parser.add_argument("--cost", type=parse_cost, default=0.002, help="işlem başına maliyet oranı")
    return parser.parse_args()


def main():
    arguments = parse_arguments()
    try:
        symbols = load_symbols()
    except (OSError, ValueError, KeyError, TypeError):
        print("HATA: settings.json okunamadı veya hatalı.")
        return 1

    results, skipped, suspicious = backtest_symbols(symbols, arguments.period, arguments.cost)

    if not results.empty:
        print_summary(results)
        RESULTS_PATH.parent.mkdir(exist_ok=True)
        try:
            results.to_csv(RESULTS_PATH, index=False, sep=";", decimal=",", encoding="utf-8-sig")
            print(f"\nAyrıntılar: {RESULTS_PATH}")
        except PermissionError:
            print("\nHATA: Sonuç dosyası yazılamadı. Excel'de açıksa kapatıp tekrar deneyin.")
    else:
        print("\nHATA: Hiçbir hisse test edilemedi.")

    if skipped:
        print("\nTEST EDİLEMEYENLER")
        for name, reason in skipped.items():
            print(f"{name}: {reason}")
    if suspicious:
        print("\nŞÜPHELİ VERİ (bir günde %25'ten fazla değişim, bölünme hatası olabilir)")
        for name, dates in suspicious.items():
            print(f"{name}: {', '.join(dates)}")
    return 1 if results.empty else 0


if __name__ == "__main__":
    sys.exit(main())

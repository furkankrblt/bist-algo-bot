import time

import pandas as pd
import yfinance as yf

MAX_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 2
TIMEOUT_SECONDS = 15


class DataUnavailableError(Exception):
    pass


def extract_columns(data, columns):
    if data is None or data.empty or any(column not in data for column in columns):
        return pd.DataFrame(columns=columns, dtype=float)
    extracted = {}
    for column in columns:
        values = data[column]
        extracted[column] = values.iloc[:, 0] if isinstance(values, pd.DataFrame) else values
    return pd.DataFrame(extracted).dropna()


def download_columns(symbol, period, columns):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        data = yf.download(symbol, period=period, progress=False, timeout=TIMEOUT_SECONDS)
        prices = extract_columns(data, columns)
        if not prices.empty:
            return prices
        if attempt < MAX_ATTEMPTS:
            time.sleep(RETRY_DELAY_SECONDS)
    raise DataUnavailableError(f"No price data for {symbol}")


def fetch_closes(symbol, period="60d"):
    return download_columns(symbol, period, ["Close"])["Close"]


def fetch_prices(symbol, period="5y"):
    prices = download_columns(symbol, period, ["Open", "Close"])
    return prices[(prices > 0).all(axis=1)]

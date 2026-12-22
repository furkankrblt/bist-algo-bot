import pandas as pd
import pytest

import main
from data_fetcher import DataUnavailableError
from telegram_client import TelegramError


@pytest.fixture
def bot(monkeypatch):
    sent = []

    def fetch(symbol):
        if symbol == "BAD.IS":
            raise DataUnavailableError(symbol)
        if symbol == "BUG.IS":
            raise RuntimeError(symbol)
        length = 10 if symbol == "NEW.IS" else 30
        return pd.Series(range(1, length + 1), index=pd.date_range("2026-01-01", periods=length), dtype=float)

    monkeypatch.setenv("TELEGRAM_TOKEN", "token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    monkeypatch.setattr(main, "configure_logging", lambda: None)
    monkeypatch.setattr(main, "load_symbols", lambda: ["BAD.IS", "BUG.IS", "NEW.IS", "GOOD.IS"])
    monkeypatch.setattr(main.data_fetcher, "fetch_closes", fetch)
    monkeypatch.setattr(main.telegram_client, "send_message", lambda token, chat_id, text: sent.append(text))
    return sent


def test_failed_symbols_do_not_stop_the_report(bot):
    assert main.main() == 0
    assert "HİSSE: GOOD" in bot[0]
    assert "BAD: Veri alınamadı" in bot[0]
    assert "BUG: Veri alınamadı" in bot[0]
    assert "NEW: Yeterli geçmiş veri yok" in bot[0]


def test_send_failure_is_not_reported_as_success(bot, monkeypatch, capsys):
    def fail(token, chat_id, text):
        raise TelegramError("HTTP 401: Unauthorized")

    monkeypatch.setattr(main.telegram_client, "send_message", fail)
    assert main.main() == 1
    output = capsys.readouterr().out
    assert "gönderilemedi" in output
    assert "Rapor gönderildi" not in output

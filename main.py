import json
import logging
import os
import sys
from datetime import date
from logging.handlers import RotatingFileHandler
from pathlib import Path

from dotenv import load_dotenv

import data_fetcher
import report
import strategy
import telegram_client

BASE_DIR = Path(__file__).resolve().parent
SETTINGS_PATH = BASE_DIR / "settings.json"
ENV_PATH = BASE_DIR / ".env"
LOG_PATH = BASE_DIR / "logs" / "bot.log"

logger = logging.getLogger("bist_bot")


def configure_logging():
    LOG_PATH.parent.mkdir(exist_ok=True)
    handler = RotatingFileHandler(LOG_PATH, maxBytes=500_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)


def load_symbols():
    settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8-sig"))
    symbols = settings["symbols"]
    if not isinstance(symbols, list) or not symbols:
        raise ValueError("symbols must be a non-empty list")
    return symbols


def analyze_symbols(symbols):
    analyses = {}
    failures = {}
    for symbol in symbols:
        try:
            analyses[symbol] = strategy.analyze(data_fetcher.fetch_closes(symbol))
        except strategy.InsufficientDataError as error:
            logger.warning("%s skipped: %s", symbol, error)
            failures[symbol] = report.SHORT_HISTORY
        except data_fetcher.DataUnavailableError as error:
            logger.warning("%s skipped: %s", symbol, error)
            failures[symbol] = report.NO_DATA
        except Exception:
            logger.exception("%s failed unexpectedly", symbol)
            failures[symbol] = report.NO_DATA
    return analyses, failures


def show_chat_id(token):
    print("Chat ID tanımlı değil, bota gönderilen son mesaj aranıyor...")
    try:
        chat_id = telegram_client.find_chat_id(token)
    except telegram_client.TelegramError as error:
        logger.error("Chat ID lookup failed: %s", error)
        print(f"HATA: Telegram'a ulaşılamadı ({error}).")
        return
    if chat_id is None:
        print("HATA: Mesaj bulunamadı. Önce Telegram'dan botunuza bir mesaj gönderin.")
        return
    print(f"Chat ID'niz: {chat_id}")
    print("Bu sayıyı .env dosyasındaki TELEGRAM_CHAT_ID satırına yazıp programı tekrar çalıştırın.")


def main():
    configure_logging()
    load_dotenv(ENV_PATH, encoding="utf-8-sig")
    token = os.getenv("TELEGRAM_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    if not token:
        logger.error("TELEGRAM_TOKEN is missing")
        print("HATA: TELEGRAM_TOKEN bulunamadı. .env.example dosyasını .env olarak kopyalayıp doldurun.")
        return 1

    if not chat_id:
        logger.error("TELEGRAM_CHAT_ID is missing")
        show_chat_id(token)
        return 1

    try:
        symbols = load_symbols()
    except (OSError, ValueError, KeyError, TypeError) as error:
        logger.error("Settings could not be loaded: %r", error)
        print("HATA: settings.json okunamadı veya hatalı.")
        return 1

    print(f"{len(symbols)} hisse taranıyor...")
    logger.info("Scan started for %d symbols", len(symbols))
    analyses, failures = analyze_symbols(symbols)

    try:
        for message in report.build_messages(analyses, failures, date.today()):
            telegram_client.send_message(token, chat_id, message)
    except telegram_client.TelegramError as error:
        logger.error("Report could not be sent: %s", error)
        print(f"HATA: Rapor Telegram'a gönderilemedi ({error}).")
        return 1

    logger.info("Report sent: %d analyzed, %d failed", len(analyses), len(failures))
    print(f"Rapor gönderildi. Analiz edilen: {len(analyses)}, edilemeyen: {len(failures)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

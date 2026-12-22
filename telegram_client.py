import time

import requests

API_URL = "https://api.telegram.org/bot{token}/{method}"
MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 3
MAX_RETRY_AFTER_SECONDS = 60
TIMEOUT_SECONDS = 15


class TelegramError(Exception):
    pass


def parse_body(response):
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def call_api(token, method, payload=None):
    url = API_URL.format(token=token, method=method)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        delay = RETRY_DELAY_SECONDS * attempt
        retryable = False
        try:
            response = requests.post(url, json=payload or {}, timeout=TIMEOUT_SECONDS)
        except requests.ConnectionError as error:
            message = type(error).__name__
            retryable = True
        except requests.RequestException as error:
            message = type(error).__name__
        else:
            body = parse_body(response)
            if response.status_code == 200 and body.get("ok"):
                return body.get("result")
            message = f"HTTP {response.status_code}: {body.get('description', 'no description')}"
            if response.status_code == 429:
                delay = body.get("parameters", {}).get("retry_after", delay)
                retryable = delay <= MAX_RETRY_AFTER_SECONDS
            elif response.status_code >= 500:
                retryable = True
        if not retryable or attempt == MAX_ATTEMPTS:
            raise TelegramError(message)
        time.sleep(delay)


def send_message(token, chat_id, text):
    call_api(token, "sendMessage", {"chat_id": chat_id, "text": text})


def find_chat_id(token):
    updates = call_api(token, "getUpdates") or []
    for update in reversed(updates):
        chat = update.get("message", {}).get("chat", {})
        if "id" in chat:
            return chat["id"]
    return None

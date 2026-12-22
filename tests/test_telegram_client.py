import pytest
import requests

import telegram_client

TOKEN = "secret-token"


class FakeResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self.body = body

    def json(self):
        if self.body is None:
            raise ValueError
        return self.body


@pytest.fixture
def fake_post(monkeypatch):
    calls = []
    outcomes = []

    def post(url, json, timeout):
        calls.append(json)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(telegram_client.requests, "post", post)
    monkeypatch.setattr(telegram_client.time, "sleep", lambda seconds: None)
    return calls, outcomes


def test_client_error_is_raised_without_retry(fake_post):
    calls, outcomes = fake_post
    outcomes.append(FakeResponse(401, {"ok": False, "description": "Unauthorized"}))
    with pytest.raises(telegram_client.TelegramError, match="401: Unauthorized"):
        telegram_client.send_message(TOKEN, "1", "text")
    assert len(calls) == 1


@pytest.mark.parametrize(
    "failure",
    [
        FakeResponse(502, None),
        FakeResponse(429, {"ok": False, "parameters": {"retry_after": 5}}),
        requests.ConnectionError(),
    ],
)
def test_temporary_error_is_retried(fake_post, failure):
    calls, outcomes = fake_post
    outcomes += [failure, FakeResponse(200, {"ok": True, "result": {}})]
    telegram_client.send_message(TOKEN, "1", "text")
    assert len(calls) == 2


def test_read_timeout_is_not_retried(fake_post):
    calls, outcomes = fake_post
    outcomes.append(requests.ReadTimeout())
    with pytest.raises(telegram_client.TelegramError):
        telegram_client.send_message(TOKEN, "1", "text")
    assert len(calls) == 1


def test_token_is_not_exposed_in_errors(fake_post):
    _, outcomes = fake_post
    outcomes += [requests.ConnectionError(f"url: /bot{TOKEN}/sendMessage")] * 3
    with pytest.raises(telegram_client.TelegramError) as caught:
        telegram_client.send_message(TOKEN, "1", "text")
    assert TOKEN not in str(caught.value)
    assert caught.value.__context__ is None


def test_find_chat_id_skips_other_updates(fake_post):
    _, outcomes = fake_post
    updates = [{"message": {"chat": {"id": 42}}}, {"my_chat_member": {}}]
    outcomes.append(FakeResponse(200, {"ok": True, "result": updates}))
    assert telegram_client.find_chat_id(TOKEN) == 42

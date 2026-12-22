import pandas as pd
import pytest

import data_fetcher


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(data_fetcher.time, "sleep", lambda seconds: None)


def test_missing_closes_are_dropped(monkeypatch):
    frame = pd.DataFrame({("Close", "ASELS.IS"): [1.0, None, 3.0, None]})
    monkeypatch.setattr(data_fetcher.yf, "download", lambda *args, **kwargs: frame)
    assert data_fetcher.fetch_closes("ASELS.IS").tolist() == [1.0, 3.0]


def test_empty_data_raises(monkeypatch):
    monkeypatch.setattr(data_fetcher.yf, "download", lambda *args, **kwargs: pd.DataFrame())
    with pytest.raises(data_fetcher.DataUnavailableError):
        data_fetcher.fetch_closes("ASELS.IS")


def test_retry_recovers_from_empty_response(monkeypatch):
    responses = iter([pd.DataFrame(), pd.DataFrame({"Close": [5.0]})])
    monkeypatch.setattr(data_fetcher.yf, "download", lambda *args, **kwargs: next(responses))
    assert data_fetcher.fetch_closes("ASELS.IS").tolist() == [5.0]

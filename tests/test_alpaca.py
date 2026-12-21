import httpx
import pytest

from fluxus.providers.alpaca import AlpacaClient


def test_successful_retrieval() -> None:
    bars = {"AAPL": [{"t": "2024-01-02T05:00:00Z", "c": 185}], "MSFT": [{"c": 370}]}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert str(request.url).split("?")[0] == (
            "https://data.alpaca.markets/v2/stocks/bars"
        )
        assert request.headers["APCA-API-KEY-ID"] == "test-key"
        assert request.headers["APCA-API-SECRET-KEY"] == "test-secret"
        assert dict(request.url.params) == {
            "symbols": "AAPL,MSFT",
            "start": "2024-01-01",
            "end": "2024-01-31",
            "timeframe": "1Day",
            "feed": "sip",
            "adjustment": "raw",
        }
        return httpx.Response(200, json={"bars": bars, "next_page_token": None})

    transport = httpx.MockTransport(handler)
    with AlpacaClient("test-key", "test-secret", transport=transport) as client:
        result = client.get_historical_bars(
            ["AAPL", "MSFT"], "2024-01-01", "2024-01-31"
        )
    assert result == bars


def test_pagination_merges_bars_and_symbols() -> None:
    requests = []
    first_bar = {"t": "2024-01-02T15:00:00Z", "c": 185}
    second_bar = {"t": "2024-01-02T16:00:00Z", "c": 186}
    other_bar = {"t": "2024-01-02T15:00:00Z", "c": 370}

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(
                200, json={"bars": {"AAPL": [first_bar]}, "next_page_token": "next"}
            )
        assert len(requests) == 2
        return httpx.Response(
            200,
            json={
                "bars": {"AAPL": [second_bar], "MSFT": [other_bar]},
                "next_page_token": None,
            },
        )

    transport = httpx.MockTransport(handler)
    with AlpacaClient("test-key", "test-secret", transport=transport) as client:
        result = client.get_historical_bars(
            ["AAPL", "MSFT"], "2024-01-01", "2024-01-31", timeframe="1Hour"
        )
    assert result == {"AAPL": [first_bar, second_bar], "MSFT": [other_bar]}
    assert len(requests) == 2
    first_params = dict(requests[0].url.params)
    assert first_params["timeframe"] == "1Hour"
    assert "page_token" not in first_params
    assert dict(requests[1].url.params) == {**first_params, "page_token": "next"}


@pytest.mark.parametrize(
    ("bars", "expected"),
    [
        (None, {"AAPL": [], "MSFT": []}),
        ({}, {"AAPL": [], "MSFT": []}),
        ({"AAPL": [{"c": 185}]}, {"AAPL": [{"c": 185}], "MSFT": []}),
    ],
    ids=["null-bars", "empty-bars", "missing-symbol"],
)
def test_missing_market_data(bars: dict | None, expected: dict) -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"bars": bars})
    )
    with AlpacaClient("test-key", "test-secret", transport=transport) as client:
        assert (
            client.get_historical_bars(["AAPL", "MSFT"], "2024-01-01", "2024-01-31")
            == expected
        )


def test_empty_symbols_do_not_send_request() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        pytest.fail("Empty symbols must not trigger an HTTP request")

    transport = httpx.MockTransport(handler)
    with AlpacaClient("test-key", "test-secret", transport=transport) as client:
        assert client.get_historical_bars([], "2024-01-01", "2024-01-31") == {}


def test_repeated_pagination_token() -> None:
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert len(requests) <= 2
        return httpx.Response(200, json={"bars": {}, "next_page_token": "same"})

    transport = httpx.MockTransport(handler)
    with (
        AlpacaClient("test-key", "test-secret", transport=transport) as client,
        pytest.raises(ValueError, match="Repeated pagination token"),
    ):
        client.get_historical_bars(["AAPL"], "2024-01-01", "2024-01-31")
    assert len(requests) == 2


def test_authentication_failure() -> None:
    transport = httpx.MockTransport(
        lambda request: httpx.Response(401, json={"message": "Unauthorized"})
    )
    with (
        AlpacaClient("test-key", "test-secret", transport=transport) as client,
        pytest.raises(httpx.HTTPStatusError) as caught,
    ):
        client.get_historical_bars(["AAPL"], "2024-01-01", "2024-01-31")
    assert caught.value.response.status_code == 401


def test_later_page_failure() -> None:
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if len(requests) == 1:
            return httpx.Response(
                200, json={"bars": {"AAPL": [{"c": 185}]}, "next_page_token": "next"}
            )
        assert request.url.params["page_token"] == "next"
        return httpx.Response(500)

    transport = httpx.MockTransport(handler)
    with (
        AlpacaClient("test-key", "test-secret", transport=transport) as client,
        pytest.raises(httpx.HTTPStatusError) as caught,
    ):
        client.get_historical_bars(["AAPL"], "2024-01-01", "2024-01-31")
    assert caught.value.response.status_code == 500
    assert len(requests) == 2


def test_timeout_closes_client() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Read timed out", request=request)

    transport = httpx.MockTransport(handler)
    with (
        pytest.raises(httpx.ReadTimeout),
        AlpacaClient("test-key", "test-secret", transport=transport) as client,
    ):
        client.get_historical_bars(["AAPL"], "2024-01-01", "2024-01-31")
    assert client._client.is_closed

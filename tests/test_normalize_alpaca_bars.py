from datetime import UTC, datetime

import pytest

from fluxus.providers.alpaca import normalize_alpaca_bars
from fluxus.schemas.market_bar import MarketBar

RAW_BAR = {
    "t": "2024-01-02T15:00:00Z",
    "o": 100.0,
    "h": 110.0,
    "l": 90.0,
    "c": 105.0,
    "v": 200,
    "vw": 102.0,
}


def test_normalize_multiple_symbols_and_bars() -> None:
    raw_data = {
        "AAPL": [RAW_BAR, RAW_BAR | {"t": "2024-01-02T18:00:00+02:00"}],
        "MSFT": [RAW_BAR | {"t": "2024-01-02T10:00:00-05:00"}],
    }

    bars = normalize_alpaca_bars(raw_data, "1Hour")

    assert bars == [
        MarketBar(
            symbol=symbol,
            timestamp=timestamp,
            timeframe="1Hour",
            open_price=100.0,
            high_price=110.0,
            low_price=90.0,
            close_price=105.0,
            volume=200,
            vwap=102.0,
        )
        for symbol, timestamp in [
            ("AAPL", datetime(2024, 1, 2, 15, tzinfo=UTC)),
            ("AAPL", datetime(2024, 1, 2, 16, tzinfo=UTC)),
            ("MSFT", datetime(2024, 1, 2, 15, tzinfo=UTC)),
        ]
    ]
    assert all(bar.timestamp.tzinfo is UTC for bar in bars)


@pytest.mark.parametrize("raw_data", [{}, {"AAPL": [], "MSFT": []}])
def test_empty_market_data(raw_data: dict) -> None:
    assert normalize_alpaca_bars(raw_data, "1Day") == []


def test_naive_timestamp() -> None:
    raw_data = {"AAPL": [RAW_BAR | {"t": "2024-01-02T15:00:00"}]}
    with pytest.raises(ValueError, match="timezone-aware"):
        normalize_alpaca_bars(raw_data, "1Day")

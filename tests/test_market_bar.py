from datetime import UTC, datetime

import pytest

from fluxus.schemas.market_bar import MarketBar

VALID_BAR = {
    "symbol": "AAPL",
    "timestamp": datetime(2024, 1, 2, tzinfo=UTC),
    "timeframe": "1Day",
    "open_price": 100.0,
    "high_price": 110.0,
    "low_price": 90.0,
    "close_price": 105.0,
    "volume": 100,
    "vwap": 102.0,
}


def test_valid_boundary_values() -> None:
    MarketBar(
        symbol="AAPL",
        timestamp=datetime(2024, 1, 2, tzinfo=UTC),
        timeframe="1Day",
        open_price=100.0,
        high_price=100.0,
        low_price=100.0,
        close_price=100.0,
        volume=0,
        vwap=100.0,
    )


@pytest.mark.parametrize("field", ["symbol", "timeframe"])
@pytest.mark.parametrize("value", ["", " \t\n"])
def test_blank_symbol_or_timeframe(field: str, value: str) -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        MarketBar(**(VALID_BAR | {field: value}))


def test_naive_timestamp() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        MarketBar(**(VALID_BAR | {"timestamp": datetime(2024, 1, 2)}))


@pytest.mark.parametrize(
    "field", ["open_price", "high_price", "low_price", "close_price", "vwap"]
)
@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf")])
def test_non_finite_price(field: str, value: float) -> None:
    with pytest.raises(ValueError, match="must be finite"):
        MarketBar(**(VALID_BAR | {field: value}))


@pytest.mark.parametrize(
    "field", ["open_price", "high_price", "low_price", "close_price", "vwap"]
)
@pytest.mark.parametrize("value", [0.0, -1.0])
def test_non_positive_price(field: str, value: float) -> None:
    with pytest.raises(ValueError, match="must be positive"):
        MarketBar(**(VALID_BAR | {field: value}))


def test_negative_volume() -> None:
    with pytest.raises(ValueError, match="volume must be non-negative"):
        MarketBar(**(VALID_BAR | {"volume": -1}))


def test_high_below_low() -> None:
    with pytest.raises(ValueError, match="High price must not be lower than low"):
        MarketBar(**(VALID_BAR | {"high_price": 89.0}))


@pytest.mark.parametrize("field", ["open_price", "close_price", "vwap"])
@pytest.mark.parametrize("value", [89.0, 111.0])
def test_price_outside_low_high_range(field: str, value: float) -> None:
    with pytest.raises(ValueError, match="must be within the low-high range"):
        MarketBar(**(VALID_BAR | {field: value}))

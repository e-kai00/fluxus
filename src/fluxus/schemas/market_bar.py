from dataclasses import dataclass
from datetime import datetime
import math


@dataclass(frozen=True)
class MarketBar:
    symbol: str
    timestamp: datetime
    timeframe: str
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: int
    vwap: float

    def __post_init__(self) -> None:
        if not self.symbol.strip():
            raise ValueError("Symbol must not be empty")

        if not self.timeframe.strip():
            raise ValueError("Timeframe must not be empty")

        if self.timestamp.utcoffset() is None:
            raise ValueError("Timestamp must be timezone-aware")

        prices = [
            self.open_price,
            self.close_price,
            self.high_price,
            self.low_price,
            self.vwap,
        ]

        if not all(math.isfinite(price) for price in prices):
            raise ValueError("All prices and VWAP must be finite")

        if not all(price > 0 for price in prices):
            raise ValueError("All prices and VWAP must be positive")

        if self.volume < 0:
            raise ValueError("Trading volume must be non-negative")

        if self.high_price < self.low_price:
            raise ValueError("High price must not be lower than low price")

        if not all(
            self.low_price <= price <= self.high_price
            for price in [self.open_price, self.close_price, self.vwap]
        ):
            raise ValueError("Open price, close price and VWAP must be within the low-high range")
        
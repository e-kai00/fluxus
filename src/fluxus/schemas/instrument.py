from dataclasses import dataclass
from enum import StrEnum


class AssetType(StrEnum):
    STOCK = "stock"
    ETF = "etf"


@dataclass(frozen=True)
class Instrument:
    symbol: str
    name: str
    asset_type: AssetType

    def __post_init__(self) -> None:
        symbol = self.symbol.strip().upper()
        if not symbol:
            raise ValueError("Symbol must not be empty")
        if not self.name.strip():
            raise ValueError("Name must not be empty")
        asset_type = AssetType(self.asset_type)

        object.__setattr__(self, "symbol", symbol)
        object.__setattr__(self, "asset_type", asset_type)

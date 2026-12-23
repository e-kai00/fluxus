import pytest

from fluxus.schemas.instrument import AssetType, Instrument


def test_normalized_symbol() -> None:
    instrument = Instrument(
        symbol=" \taApL\n", name="Apple", asset_type=AssetType.STOCK
    )
    assert instrument.symbol == "AAPL"


@pytest.mark.parametrize("field", ["symbol", "name"])
@pytest.mark.parametrize("value", ["", " \t\n"])
def test_blank_symbol_or_name(field: str, value: str) -> None:
    values = {"symbol": "AAPL", "name": "Apple", "asset_type": AssetType.STOCK}
    with pytest.raises(ValueError, match="must not be empty"):
        Instrument(**(values | {field: value}))


def test_invalid_asset_type() -> None:
    with pytest.raises(ValueError, match="AssetType"):
        Instrument(symbol="AAPL", name="Apple", asset_type="bond")


def test_asset_type_string_conversion() -> None:
    instrument = Instrument(symbol="AAPL", name="Apple", asset_type="stock")
    assert instrument.asset_type is AssetType.STOCK

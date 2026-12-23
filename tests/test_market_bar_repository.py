from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fluxus.schemas.instrument import AssetType, Instrument
from fluxus.schemas.market_bar import MarketBar
from fluxus.storage.repositories.instrument import InstrumentRepository
from fluxus.storage.repositories.market_bar import MarketBarRepository

pytestmark = pytest.mark.asyncio

START = datetime(2024, 1, 1, tzinfo=UTC)
BAR = MarketBar(
    symbol="AAPL",
    timeframe="1Day",
    timestamp=START,
    open_price=100.0,
    high_price=110.0,
    low_price=90.0,
    close_price=105.0,
    vwap=102.0,
    volume=200,
)


async def test_filter_order_and_utc(database_session: AsyncSession) -> None:
    instruments = InstrumentRepository(database_session)
    await instruments.save(Instrument("AAPL", "Apple", AssetType.STOCK))
    await instruments.save(Instrument("MSFT", "Microsoft", AssetType.STOCK))
    repository = MarketBarRepository(database_session)
    later = replace(BAR, timestamp=START + timedelta(days=1))
    end = START + timedelta(days=2)
    await repository.save(
        [
            replace(BAR, timestamp=end),
            later,
            replace(BAR, symbol="MSFT"),
            replace(BAR, timeframe="1Hour"),
            BAR,
            replace(BAR, timestamp=START - timedelta(days=1)),
        ]
    )
    assert await database_session.scalar(text("SHOW timezone")) == "UTC"

    bars = await repository.get(" \taApL\n", "1Day", START, end)

    assert bars == [BAR, later]
    assert await repository.get("MSFT", "1Day", START, end) == [
        replace(BAR, symbol="MSFT")
    ]
    assert all(bar.timestamp.utcoffset() == timedelta(0) for bar in bars)
    assert await repository.get("AAPL", "1Week", START, end) == []
    assert await repository.get("AAPL", "1Day", end, end) == []


async def test_upsert_corrected_bar(database_session: AsyncSession) -> None:
    await InstrumentRepository(database_session).save(
        Instrument("AAPL", "Apple", AssetType.STOCK)
    )
    repository = MarketBarRepository(database_session)
    corrected = replace(
        BAR,
        open_price=101.0,
        high_price=111.0,
        low_price=91.0,
        close_price=106.0,
        vwap=103.0,
        volume=250,
    )

    await repository.save([BAR])
    await repository.save([corrected])

    assert await repository.get("AAPL", "1Day", START, START + timedelta(days=1)) == [
        corrected
    ]


async def test_duplicate_bar_last_wins(database_session: AsyncSession) -> None:
    await InstrumentRepository(database_session).save(
        Instrument("AAPL", "Apple", AssetType.STOCK)
    )
    repository = MarketBarRepository(database_session)
    corrected = replace(BAR, close_price=106.0, volume=250)

    await repository.save([BAR, corrected])

    assert await repository.get("AAPL", "1Day", START, START + timedelta(days=1)) == [
        corrected
    ]


async def test_unknown_instrument_prevents_inserts(
    database_session: AsyncSession,
) -> None:
    instruments = InstrumentRepository(database_session)
    apple = Instrument("AAPL", "Apple", AssetType.STOCK)
    await instruments.save(apple)
    repository = MarketBarRepository(database_session)
    known_bars = [
        replace(BAR, timestamp=START + timedelta(days=i)) for i in range(1001)
    ]

    with pytest.raises(ValueError, match="UNKNOWN"):
        await repository.save([*known_bars, replace(BAR, symbol="UNKNOWN")])

    assert (
        await repository.get("AAPL", "1Day", START, START + timedelta(days=1001)) == []
    )
    assert await instruments.get("AAPL") == apple


async def test_empty_inputs(database_session: AsyncSession) -> None:
    repository = MarketBarRepository(database_session)

    await repository.save([])

    assert not database_session.in_transaction()
    assert (
        await repository.get("UNKNOWN", "1Day", START, START + timedelta(days=1)) == []
    )


async def test_multiple_batches_and_rollback(database_session: AsyncSession) -> None:
    instruments = InstrumentRepository(database_session)
    apple = Instrument("AAPL", "Apple", AssetType.STOCK)
    await instruments.save(apple)
    await database_session.commit()
    repository = MarketBarRepository(database_session)
    bars = [replace(BAR, timestamp=START + timedelta(days=i)) for i in range(2001)]
    await repository.save(bars)

    assert (
        await repository.get("AAPL", "1Day", START, START + timedelta(days=2001))
        == bars
    )

    await database_session.rollback()

    assert (
        await repository.get("AAPL", "1Day", START, START + timedelta(days=2001)) == []
    )
    assert await instruments.get("AAPL") == apple

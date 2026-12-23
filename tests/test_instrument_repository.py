import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from fluxus.schemas.instrument import AssetType, Instrument
from fluxus.storage.models import InstrumentRecord
from fluxus.storage.repositories.instrument import InstrumentRepository


@pytest.mark.asyncio
async def test_instrument_repository(database_session: AsyncSession) -> None:
    repository = InstrumentRepository(database_session)
    assert await repository.get("UNKNOWN") is None
    assert await repository.get_all() == []

    microsoft = Instrument(" msft ", "Microsoft", AssetType.STOCK)
    apple = Instrument(" aapl ", "Apple", AssetType.STOCK)
    await repository.save(microsoft)
    await repository.save(apple)
    assert await repository.get(" \taApL\n") == apple
    assert await repository.get_all() == [apple, microsoft]

    original_id = await database_session.scalar(
        select(InstrumentRecord.id).where(InstrumentRecord.symbol == "AAPL")
    )
    updated = Instrument("AAPL", "Updated metadata", AssetType.ETF)
    await repository.save(updated)
    assert await repository.get("aapl") == updated
    assert await repository.get_all() == [updated, microsoft]
    assert (
        await database_session.scalar(
            select(InstrumentRecord.id).where(InstrumentRecord.symbol == "AAPL")
        )
        == original_id
    )

    await database_session.rollback()
    assert await repository.get_all() == []

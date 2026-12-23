from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from fluxus.schemas.instrument import Instrument
from fluxus.storage.models import InstrumentRecord


class InstrumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, instrument: Instrument) -> None:
        statement = insert(InstrumentRecord).values(
            symbol=instrument.symbol,
            name=instrument.name,
            asset_type=instrument.asset_type.value,
        )
        await self._session.execute(
            statement.on_conflict_do_update(
                index_elements=[InstrumentRecord.symbol],
                set_={
                    "name": statement.excluded.name,
                    "asset_type": statement.excluded.asset_type,
                },
            )
        )

    async def get(self, symbol: str) -> Instrument | None:
        result = await self._session.execute(
            select(
                InstrumentRecord.symbol,
                InstrumentRecord.name,
                InstrumentRecord.asset_type,
            ).where(InstrumentRecord.symbol == symbol.strip().upper())
        )
        row = result.mappings().one_or_none()
        return Instrument(**row) if row is not None else None

    async def get_all(self) -> list[Instrument]:
        result = await self._session.execute(
            select(
                InstrumentRecord.symbol,
                InstrumentRecord.name,
                InstrumentRecord.asset_type,
            ).order_by(InstrumentRecord.symbol)
        )
        return [Instrument(**row) for row in result.mappings()]

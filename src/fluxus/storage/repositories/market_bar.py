from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from fluxus.schemas.market_bar import MarketBar
from fluxus.storage.models import InstrumentRecord, MarketBarRecord


class MarketBarRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, bars: list[MarketBar]) -> None:
        if not bars:
            return

        # for cases when batch contains duplicate market bars with different prices
        unique_bars = {(bar.symbol, bar.timeframe, bar.timestamp): bar for bar in bars}
        symbols = {bar.symbol for bar in unique_bars.values()}
        result = await self._session.execute(
            select(InstrumentRecord.symbol, InstrumentRecord.id).where(
                InstrumentRecord.symbol.in_(symbols)
            )
        )
        instrument_ids = dict(result.all())
        unknown_symbols = symbols - instrument_ids.keys()
        if unknown_symbols:
            raise ValueError(
                f"Unknown instruments: {', '.join(sorted(unknown_symbols))}"
            )

        records = [
            {
                "instrument_id": instrument_ids[bar.symbol],
                "timeframe": bar.timeframe,
                "timestamp": bar.timestamp,
                "open_price": bar.open_price,
                "high_price": bar.high_price,
                "low_price": bar.low_price,
                "close_price": bar.close_price,
                "vwap": bar.vwap,
                "volume": bar.volume,
            }
            for bar in unique_bars.values()
        ]
        batch_size = 1000
        for offset in range(0, len(records), batch_size):
            batch = records[offset : offset + batch_size]
            statement = insert(MarketBarRecord).values(batch)
            await self._session.execute(
                statement.on_conflict_do_update(
                    index_elements=[
                        MarketBarRecord.instrument_id,
                        MarketBarRecord.timeframe,
                        MarketBarRecord.timestamp,
                    ],
                    set_={
                        "open_price": statement.excluded.open_price,
                        "high_price": statement.excluded.high_price,
                        "low_price": statement.excluded.low_price,
                        "close_price": statement.excluded.close_price,
                        "vwap": statement.excluded.vwap,
                        "volume": statement.excluded.volume,
                    },
                )
            )

    async def get(
        self,
        symbol: str,
        timeframe: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[MarketBar]:
        """Return UTC bars in ascending order for the interval [start_date, end_date)."""
        result = await self._session.execute(
            select(
                InstrumentRecord.symbol,
                MarketBarRecord.timeframe,
                MarketBarRecord.timestamp,
                MarketBarRecord.open_price,
                MarketBarRecord.high_price,
                MarketBarRecord.low_price,
                MarketBarRecord.close_price,
                MarketBarRecord.vwap,
                MarketBarRecord.volume,
            )
            .select_from(MarketBarRecord)
            .join(
                InstrumentRecord, MarketBarRecord.instrument_id == InstrumentRecord.id
            )
            .where(
                InstrumentRecord.symbol == symbol.strip().upper(),
                MarketBarRecord.timeframe == timeframe,
                MarketBarRecord.timestamp >= start_date,
                MarketBarRecord.timestamp < end_date,
            )
            .order_by(MarketBarRecord.timestamp)
        )
        return [MarketBar(**row) for row in result.mappings()]

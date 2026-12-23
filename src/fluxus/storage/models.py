from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Double,
    ForeignKey,
    Identity,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class InstrumentRecord(Base):
    __tablename__ = "instruments"
    __table_args__ = (UniqueConstraint("symbol", name="uq_instruments_symbol"),)

    id: Mapped[int] = mapped_column(
        Integer, Identity(), primary_key=True, nullable=False
    )
    symbol: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    asset_type: Mapped[str] = mapped_column(String, nullable=False)


class MarketBarRecord(Base):
    __tablename__ = "market_bars"
    __table_args__ = (
        CheckConstraint("volume >= 0", name="ck_market_bars_volume_non_negative"),
    )

    instrument_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("instruments.id"), primary_key=True, nullable=False
    )
    timeframe: Mapped[str] = mapped_column(String, primary_key=True, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), primary_key=True, nullable=False
    )
    open_price: Mapped[float] = mapped_column(Double, nullable=False)
    high_price: Mapped[float] = mapped_column(Double, nullable=False)
    low_price: Mapped[float] = mapped_column(Double, nullable=False)
    close_price: Mapped[float] = mapped_column(Double, nullable=False)
    vwap: Mapped[float] = mapped_column(Double, nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, nullable=False)

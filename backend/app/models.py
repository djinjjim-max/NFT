"""SQLAlchemy ORM models for all database tables."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    String, Integer, Float, Boolean, DateTime, Text, BigInteger,
    UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ──────────────────────────────────────────────
# Table 1: gifts — NFT gifts on sale
# ──────────────────────────────────────────────
class Gift(Base):
    __tablename__ = "gifts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    gift_id: Mapped[str] = mapped_column(String, unique=True, index=True)

    collection_name: Mapped[str] = mapped_column(String, index=True)
    title: Mapped[str] = mapped_column(String)
    number: Mapped[int] = mapped_column(Integer)

    model_name: Mapped[str] = mapped_column(String, index=True)
    model_rarity_per_mille: Mapped[int | None] = mapped_column(Integer, nullable=True)

    symbol_name: Mapped[str] = mapped_column(String, default="")
    symbol_rarity_per_mille: Mapped[int | None] = mapped_column(Integer, nullable=True)
    symbol_image_url: Mapped[str] = mapped_column(String, default="")

    backdrop_name: Mapped[str] = mapped_column(String, default="")
    backdrop_rarity_per_mille: Mapped[int | None] = mapped_column(Integer, nullable=True)
    backdrop_center_color: Mapped[str] = mapped_column(String, default="")
    backdrop_edge_color: Mapped[str] = mapped_column(String, default="")
    backdrop_symbol_color: Mapped[str] = mapped_column(String, default="")

    image_url: Mapped[str] = mapped_column(String, default="")

    sale_price_nano: Mapped[int] = mapped_column(BigInteger, default=0)
    sale_price_ton: Mapped[float] = mapped_column(Float, default=0.0)
    sale_price_without_fee: Mapped[int] = mapped_column(BigInteger, default=0)

    sales_count: Mapped[int] = mapped_column(Integer, default=0)
    is_on_sale: Mapped[bool] = mapped_column(Boolean, default=True)

    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, default=_now)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)


# ──────────────────────────────────────────────
# Table 2: model_info — model rarity + floor price
# ──────────────────────────────────────────────
class ModelInfo(Base):
    __tablename__ = "model_info"
    __table_args__ = (
        UniqueConstraint("collection_name", "model_name", name="uq_collection_model"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    collection_name: Mapped[str] = mapped_column(String, index=True)
    model_name: Mapped[str] = mapped_column(String, index=True)

    rarity_per_mille: Mapped[int] = mapped_column(Integer, default=0)
    floor_price_nano: Mapped[int] = mapped_column(BigInteger, default=0)
    floor_price_ton: Mapped[float] = mapped_column(Float, default=0.0)
    dominant_color: Mapped[str] = mapped_column(String, default="")  # top-1 color from sticker
    palette: Mapped[str] = mapped_column(Text, default="")  # JSON [[hex, weight], ...] top-k

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)


# ──────────────────────────────────────────────
# Table 3: backdrops — backdrop rarity info
# ──────────────────────────────────────────────
class Backdrop(Base):
    __tablename__ = "backdrops"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String, unique=True, index=True)
    rarity_per_mille: Mapped[int] = mapped_column(Integer, default=0)
    color_center: Mapped[str | None] = mapped_column(String, nullable=True)
    color_edge: Mapped[str | None] = mapped_column(String, nullable=True)


# ──────────────────────────────────────────────
# Table 4: analysis_results — scoring output
# ──────────────────────────────────────────────
class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    gift_id: Mapped[str] = mapped_column(String, index=True)

    score_total: Mapped[float] = mapped_column(Float, default=0)
    price_score: Mapped[float] = mapped_column(Float, default=0)
    rarity_score: Mapped[float] = mapped_column(Float, default=0)
    backdrop_score: Mapped[float] = mapped_column(Float, default=0)
    symbol_score: Mapped[float] = mapped_column(Float, default=0)
    number_score: Mapped[float] = mapped_column(Float, default=0)
    visual_harmony_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    discount_percent: Mapped[float] = mapped_column(Float, default=0)
    is_beautiful_number: Mapped[bool] = mapped_column(Boolean, default=False)
    recommendation: Mapped[str] = mapped_column(String, default="SKIP")  # BUY / WATCH / SKIP
    reasons: Mapped[str] = mapped_column(Text, default="[]")  # JSON array of strings

    analyzed_at: Mapped[datetime] = mapped_column(DateTime, default=_now)


# ──────────────────────────────────────────────
# Table 6: collection_info — per-collection floor + volume
# ──────────────────────────────────────────────
class CollectionInfo(Base):
    __tablename__ = "collection_info"

    name: Mapped[str] = mapped_column(String, primary_key=True)
    floor_nano: Mapped[int] = mapped_column(BigInteger, default=0)
    floor_ton: Mapped[float] = mapped_column(Float, default=0.0)
    prev_day_floor_ton: Mapped[float] = mapped_column(Float, default=0.0)
    volume_ton: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now)


# ──────────────────────────────────────────────
# Table 5: price_history — price snapshots
# ──────────────────────────────────────────────
class PriceHistory(Base):
    __tablename__ = "price_history"
    __table_args__ = (
        Index("ix_price_history_gift_time", "gift_id", "recorded_at"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=_uuid)
    gift_id: Mapped[str] = mapped_column(String, index=True)

    price_nano: Mapped[int] = mapped_column(BigInteger, default=0)
    price_ton: Mapped[float] = mapped_column(Float, default=0.0)

    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=_now)

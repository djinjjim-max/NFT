"""REST endpoints for gift listing, detail, and price history."""

import json
from datetime import datetime, timezone, timedelta
from typing import Any, Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, and_, desc, asc, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Gift, ModelInfo, AnalysisResult, PriceHistory, CollectionInfo

router = APIRouter(prefix="/api", tags=["gifts"])


def _serialize_gift(
    gift: Gift,
    analysis: AnalysisResult | None,
    floor_ton: float,
    collection: CollectionInfo | None = None,
) -> dict[str, Any]:
    reasons: list[str] = []
    if analysis and analysis.reasons:
        try:
            reasons = json.loads(analysis.reasons)
        except Exception:
            reasons = []
    return {
        "gift_id": gift.gift_id,
        "collection_name": gift.collection_name,
        "title": gift.title,
        "number": gift.number,
        "image_url": gift.image_url,
        "model_name": gift.model_name,
        "model_rarity_per_mille": gift.model_rarity_per_mille,
        "symbol_name": gift.symbol_name,
        "symbol_rarity_per_mille": gift.symbol_rarity_per_mille,
        "symbol_image_url": gift.symbol_image_url,
        "backdrop_name": gift.backdrop_name,
        "backdrop_rarity_per_mille": gift.backdrop_rarity_per_mille,
        "backdrop_center_color": gift.backdrop_center_color,
        "backdrop_edge_color": gift.backdrop_edge_color,
        "backdrop_symbol_color": gift.backdrop_symbol_color,
        "sale_price_ton": gift.sale_price_ton,
        "sale_price_nano": gift.sale_price_nano,
        "sales_count": gift.sales_count,
        "is_on_sale": gift.is_on_sale,
        "first_seen_at": (
            gift.first_seen_at.replace(tzinfo=timezone.utc).isoformat()
            if gift.first_seen_at else None
        ),
        "floor_price_ton": floor_ton,  # model floor
        "collection_floor_ton": collection.floor_ton if collection else 0.0,
        "collection_volume_ton": collection.volume_ton if collection else 0.0,
        "collection_prev_floor_ton": collection.prev_day_floor_ton if collection else 0.0,
        "updated_at": gift.updated_at.isoformat() if gift.updated_at else None,
        "analysis": {
            "score_total": analysis.score_total,
            "price_score": analysis.price_score,
            "rarity_score": analysis.rarity_score,
            "backdrop_score": analysis.backdrop_score,
            "symbol_score": analysis.symbol_score,
            "number_score": analysis.number_score,
            "visual_harmony_score": analysis.visual_harmony_score,
            "discount_percent": analysis.discount_percent,
            "is_beautiful_number": analysis.is_beautiful_number,
            "recommendation": analysis.recommendation,
            "reasons": reasons,
        } if analysis else None,
    }


@router.get("/gifts")
async def list_gifts(
    collection: str | None = None,
    recommendation: Literal["BUY", "WATCH", "SKIP"] | None = None,
    hide_skip: bool = Query(False, description="Exclude SKIP-rated gifts"),
    beautiful_number: bool = Query(False, description="Only gifts with a beautiful number"),
    min_harmony: float | None = Query(None, ge=0, le=10, description="Min color-harmony score"),
    min_score: float | None = Query(None, ge=0, le=100),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    max_rarity: int | None = Query(None, description="Max modelRarityPerMille"),
    min_collection_floor: float | None = Query(None, ge=0),
    max_collection_floor: float | None = Query(None, ge=0),
    min_volume: float | None = Query(None, ge=0, description="Min collection 24h volume (TON)"),
    listed_within_minutes: int | None = Query(None, ge=1, description="Only gifts first seen within N minutes"),
    sort_by: Literal[
        "score", "price_asc", "price_desc", "discount", "harmony",
        "volume", "collection_floor", "new", "recent",
    ] = "score",
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """List gifts on sale with joined analysis, model floor, and collection info."""
    model_join = and_(
        ModelInfo.collection_name == Gift.collection_name,
        ModelInfo.model_name == Gift.model_name,
    )
    ci_join = CollectionInfo.name == Gift.collection_name

    # Build filter conditions once, apply to both data + count queries.
    conds = [Gift.is_on_sale == True]
    if collection:
        conds.append(Gift.collection_name == collection)
    if recommendation:
        conds.append(AnalysisResult.recommendation == recommendation)
    if hide_skip:
        conds.append(AnalysisResult.recommendation != "SKIP")
    if beautiful_number:
        conds.append(AnalysisResult.is_beautiful_number == True)
    if min_harmony is not None:
        conds.append(AnalysisResult.visual_harmony_score >= min_harmony)
    if min_score is not None:
        conds.append(AnalysisResult.score_total >= min_score)
    if min_price is not None:
        conds.append(Gift.sale_price_ton >= min_price)
    if max_price is not None:
        conds.append(Gift.sale_price_ton <= max_price)
    if max_rarity is not None:
        conds.append(Gift.model_rarity_per_mille <= max_rarity)
    if min_collection_floor is not None:
        conds.append(CollectionInfo.floor_ton >= min_collection_floor)
    if max_collection_floor is not None:
        conds.append(CollectionInfo.floor_ton <= max_collection_floor)
    if min_volume is not None:
        conds.append(CollectionInfo.volume_ton >= min_volume)
    if listed_within_minutes is not None:
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=listed_within_minutes)
        conds.append(Gift.first_seen_at >= cutoff)

    stmt = (
        select(Gift, AnalysisResult, ModelInfo, CollectionInfo)
        .outerjoin(AnalysisResult, AnalysisResult.gift_id == Gift.gift_id)
        .outerjoin(ModelInfo, model_join)
        .outerjoin(CollectionInfo, ci_join)
        .where(*conds)
    )

    if sort_by == "score":
        stmt = stmt.order_by(AnalysisResult.score_total.is_(None), AnalysisResult.score_total.desc())
    elif sort_by == "price_asc":
        stmt = stmt.order_by(asc(Gift.sale_price_ton))
    elif sort_by == "price_desc":
        stmt = stmt.order_by(desc(Gift.sale_price_ton))
    elif sort_by == "discount":
        stmt = stmt.order_by(AnalysisResult.discount_percent.is_(None), AnalysisResult.discount_percent.desc())
    elif sort_by == "harmony":
        stmt = stmt.order_by(AnalysisResult.visual_harmony_score.is_(None), AnalysisResult.visual_harmony_score.desc())
    elif sort_by == "volume":
        stmt = stmt.order_by(CollectionInfo.volume_ton.is_(None), CollectionInfo.volume_ton.desc())
    elif sort_by == "collection_floor":
        stmt = stmt.order_by(CollectionInfo.floor_ton.is_(None), CollectionInfo.floor_ton.desc())
    elif sort_by == "new":
        stmt = stmt.order_by(Gift.first_seen_at.is_(None), Gift.first_seen_at.desc())
    elif sort_by == "recent":
        stmt = stmt.order_by(desc(Gift.updated_at))

    count_stmt = (
        select(func.count())
        .select_from(Gift)
        .outerjoin(AnalysisResult, AnalysisResult.gift_id == Gift.gift_id)
        .outerjoin(CollectionInfo, ci_join)
        .where(*conds)
    )
    total = (await session.execute(count_stmt)).scalar_one()

    stmt = stmt.offset((page - 1) * limit).limit(limit)
    rows = (await session.execute(stmt)).all()

    items = [
        _serialize_gift(gift, analysis, model.floor_price_ton if model else 0.0, ci)
        for gift, analysis, model, ci in rows
    ]

    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit,
    }


@router.get("/gifts/{gift_id}")
async def get_gift(gift_id: str, session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    stmt = (
        select(Gift, AnalysisResult, ModelInfo, CollectionInfo)
        .outerjoin(AnalysisResult, AnalysisResult.gift_id == Gift.gift_id)
        .outerjoin(
            ModelInfo,
            and_(
                ModelInfo.collection_name == Gift.collection_name,
                ModelInfo.model_name == Gift.model_name,
            ),
        )
        .outerjoin(CollectionInfo, CollectionInfo.name == Gift.collection_name)
        .where(Gift.gift_id == gift_id)
    )
    row = (await session.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Gift not found")
    gift, analysis, model, ci = row
    return _serialize_gift(gift, analysis, model.floor_price_ton if model else 0.0, ci)


@router.get("/gifts/{gift_id}/history")
async def get_price_history(
    gift_id: str,
    limit: int = Query(500, ge=1, le=5000),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    stmt = (
        select(PriceHistory)
        .where(PriceHistory.gift_id == gift_id)
        .order_by(desc(PriceHistory.recorded_at))
        .limit(limit)
    )
    rows = (await session.execute(stmt)).scalars().all()
    points = [
        {"t": r.recorded_at.isoformat(), "price_ton": r.price_ton}
        for r in reversed(rows)
    ]
    return {"gift_id": gift_id, "points": points}


@router.get("/collections")
async def list_collections(session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    stmt = (
        select(Gift.collection_name, func.count(Gift.id).label("count"))
        .where(Gift.is_on_sale == True)
        .group_by(Gift.collection_name)
        .order_by(desc("count"))
    )
    rows = (await session.execute(stmt)).all()
    return {
        "items": [{"name": name, "count": count} for name, count in rows if name],
    }

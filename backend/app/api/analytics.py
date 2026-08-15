"""Dashboard analytics endpoints."""

import json
from typing import Any
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models import Gift, ModelInfo, AnalysisResult
from app.api.gifts import _serialize_gift

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/stats")
async def dashboard_stats(session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    total_on_sale = (
        await session.execute(
            select(func.count(Gift.id)).where(Gift.is_on_sale == True)
        )
    ).scalar_one()

    reco_stmt = (
        select(AnalysisResult.recommendation, func.count(AnalysisResult.id))
        .join(Gift, Gift.gift_id == AnalysisResult.gift_id)
        .where(Gift.is_on_sale == True)
        .group_by(AnalysisResult.recommendation)
    )
    reco_rows = (await session.execute(reco_stmt)).all()
    reco_counts = {"BUY": 0, "WATCH": 0, "SKIP": 0}
    for name, count in reco_rows:
        if name in reco_counts:
            reco_counts[name] = count

    best_score = (
        await session.execute(
            select(func.max(AnalysisResult.score_total))
            .join(Gift, Gift.gift_id == AnalysisResult.gift_id)
            .where(Gift.is_on_sale == True)
        )
    ).scalar_one() or 0.0

    avg_discount = (
        await session.execute(
            select(func.avg(AnalysisResult.discount_percent))
            .join(Gift, Gift.gift_id == AnalysisResult.gift_id)
            .where(and_(Gift.is_on_sale == True, AnalysisResult.discount_percent > 0))
        )
    ).scalar_one() or 0.0

    collections = (
        await session.execute(
            select(func.count(func.distinct(Gift.collection_name)))
            .where(Gift.is_on_sale == True)
        )
    ).scalar_one()

    return {
        "total_on_sale": total_on_sale,
        "collections_count": collections,
        "recommendations": reco_counts,
        "best_score": round(float(best_score), 1),
        "avg_discount_percent": round(float(avg_discount), 1),
    }


@router.get("/top")
async def top_gifts(
    limit: int = Query(10, ge=1, le=100),
    recommendation: str | None = None,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    stmt = (
        select(Gift, AnalysisResult, ModelInfo)
        .join(AnalysisResult, AnalysisResult.gift_id == Gift.gift_id)
        .outerjoin(
            ModelInfo,
            and_(
                ModelInfo.collection_name == Gift.collection_name,
                ModelInfo.model_name == Gift.model_name,
            ),
        )
        .where(Gift.is_on_sale == True)
        .order_by(desc(AnalysisResult.score_total))
        .limit(limit)
    )
    if recommendation:
        stmt = stmt.where(AnalysisResult.recommendation == recommendation)

    rows = (await session.execute(stmt)).all()
    return {
        "items": [
            _serialize_gift(gift, analysis, model.floor_price_ton if model else 0.0)
            for gift, analysis, model in rows
        ]
    }


@router.get("/collections")
async def collections_stats(session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    """Per-collection: count of listings + avg discount."""
    stmt = (
        select(
            Gift.collection_name,
            func.count(Gift.id).label("count"),
            func.avg(AnalysisResult.discount_percent).label("avg_discount"),
            func.max(AnalysisResult.score_total).label("best_score"),
        )
        .outerjoin(AnalysisResult, AnalysisResult.gift_id == Gift.gift_id)
        .where(Gift.is_on_sale == True)
        .group_by(Gift.collection_name)
        .order_by(desc("count"))
    )
    rows = (await session.execute(stmt)).all()
    return {
        "items": [
            {
                "name": name or "",
                "count": count,
                "avg_discount_percent": round(float(avg or 0.0), 1),
                "best_score": round(float(best or 0.0), 1),
            }
            for name, count, avg, best in rows
        ]
    }

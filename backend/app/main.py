"""FastAPI entry point — wires DB, scheduler, and routes."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import settings
from app.database import init_db
from app.scheduler import (
    start_scheduler, stop_scheduler, get_interval, update_interval, auth,
    run_collection_pipeline, run_analysis_only, run_scan_pipeline, get_scan_status,
    run_enrich_pipeline,
)
from app.api import gifts as gifts_router
from app.api import analytics as analytics_router
from app.api import media as media_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("Database initialized")
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(
    title="MRKT NFT Gift Analyzer",
    description="Bloomberg Terminal for Telegram Gifts — analytical radar for undervalued NFTs.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(gifts_router.router)
app.include_router(analytics_router.router)
app.include_router(media_router.router)


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "has_token": auth.has_credentials,
        "auth_mode": (
            "initData" if settings.MRKT_INIT_DATA
            else "static" if settings.MRKT_TOKEN
            else "none"
        ),
        "collect_interval_minutes": get_interval(),
        "scan": get_scan_status(),
    }


@app.post("/api/scan/run")
async def trigger_scan() -> dict:
    """Manually run one real-time scan for new listings."""
    if not auth.has_credentials:
        raise HTTPException(status_code=400, detail="No MRKT credentials")
    new = await run_scan_pipeline()
    return {"ok": True, "new": new}


@app.post("/api/auth/refresh")
async def refresh_token() -> dict:
    """Force-refresh the MRKT token via /api/v1/auth using stored initData."""
    if not settings.MRKT_INIT_DATA:
        raise HTTPException(status_code=400, detail="MRKT_INIT_DATA is not configured")
    token = await auth.refresh()
    return {"ok": bool(token), "has_token": bool(token)}


class IntervalUpdate(BaseModel):
    minutes: int


@app.post("/api/scheduler/interval")
async def set_interval(payload: IntervalUpdate) -> dict:
    if payload.minutes < 1 or payload.minutes > 1440:
        raise HTTPException(status_code=400, detail="Interval must be 1..1440 minutes")
    update_interval(payload.minutes)
    return {"ok": True, "minutes": payload.minutes}


@app.post("/api/collect/run")
async def trigger_collection() -> dict:
    """Manually trigger a collection + analysis cycle (no-op if one is running)."""
    if not auth.has_credentials:
        raise HTTPException(
            status_code=400,
            detail="No MRKT credentials — set MRKT_INIT_DATA (preferred) or MRKT_TOKEN in .env",
        )
    started = await run_collection_pipeline()
    return {"ok": started, "skipped": not started}


@app.post("/api/analyze/run")
async def trigger_analysis() -> dict:
    """Re-score existing gifts (no re-fetch)."""
    started = await run_analysis_only()
    return {"ok": started, "skipped": not started}


@app.post("/api/enrich/run")
async def trigger_enrich() -> dict:
    """Re-extract model color palettes + re-score."""
    if not auth.has_credentials:
        raise HTTPException(status_code=400, detail="No MRKT credentials")
    started = await run_enrich_pipeline()
    return {"ok": started, "skipped": not started}


@app.get("/")
async def root() -> dict:
    return {"name": "MRKT NFT Gift Analyzer", "docs": "/docs"}

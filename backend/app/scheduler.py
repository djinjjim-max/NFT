"""Background scheduler for periodic data collection and analysis."""

import asyncio
import logging
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.config import settings
from app.collector import Collector
from app.analyzer import Analyzer
from app.mrkt_client import MRKTAuth

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()
_current_interval: int = settings.COLLECT_INTERVAL_MINUTES

# Shared auth service — token is cached in memory across job runs.
auth = MRKTAuth(init_data=settings.MRKT_INIT_DATA, static_token=settings.MRKT_TOKEN)

# Only one collection may run at a time — a full parse of the whole market takes
# several minutes, so a scheduled tick or manual trigger must not overlap it.
_collection_lock = asyncio.Lock()

# Real-time scan status (for /api/health + dashboard).
_last_scan_new: int = 0
_last_scan_at: datetime | None = None
_total_new_today: int = 0


async def run_collection_pipeline() -> bool:
    """Collector + analyzer, guarded against concurrent runs. Returns False if busy."""
    if _collection_lock.locked():
        logger.info("Collection already in progress — skipping this trigger")
        return False
    async with _collection_lock:
        try:
            collector = Collector(auth)
            await collector.run_full_collection()
            await Analyzer().analyze_all()
            return True
        except Exception as e:
            logger.error(f"Collection pipeline failed: {e}", exc_info=True)
            return False


async def run_enrich_pipeline() -> bool:
    """Re-extract model palettes (colors) + re-score. False if a run is busy."""
    if _collection_lock.locked():
        return False
    async with _collection_lock:
        try:
            collector = Collector(auth)
            await collector._enrich_harmony_colors()
            await Analyzer().analyze_all()
            return True
        except Exception as e:
            logger.error(f"Enrich pipeline failed: {e}", exc_info=True)
            return False


async def run_analysis_only() -> bool:
    """Re-score existing gifts without re-fetching (fast). False if a run is busy."""
    if _collection_lock.locked():
        logger.info("Pipeline busy — skipping analyze-only")
        return False
    async with _collection_lock:
        try:
            await Analyzer().analyze_all()
            return True
        except Exception as e:
            logger.error(f"Analyze-only failed: {e}", exc_info=True)
            return False


async def run_scan_pipeline() -> int:
    """Fast scan for newly-listed gifts + re-score. Returns count of new gifts."""
    global _last_scan_new, _last_scan_at, _total_new_today
    if _collection_lock.locked():
        return 0  # a full collection or analyze is running; skip this tick
    async with _collection_lock:
        try:
            collector = Collector(auth)
            new_ids = await collector.scan_new_listings(settings.SCAN_PAGES)
            if new_ids:
                await Analyzer().analyze_all()
            _last_scan_new = len(new_ids)
            _last_scan_at = datetime.now(timezone.utc)
            _total_new_today += len(new_ids)
            return len(new_ids)
        except Exception as e:
            logger.error(f"Scan pipeline failed: {e}", exc_info=True)
            return 0


def get_scan_status() -> dict:
    return {
        "enabled": settings.ENABLE_REALTIME_SCAN,
        "interval_seconds": settings.SCAN_INTERVAL_SECONDS,
        "last_scan_new": _last_scan_new,
        "last_scan_at": _last_scan_at.isoformat() if _last_scan_at else None,
        "new_today": _total_new_today,
    }


async def scan_job():
    await run_scan_pipeline()


async def collection_job():
    """Scheduled entry point."""
    logger.info("Scheduled job: starting collection + analysis...")
    await run_collection_pipeline()


def start_scheduler():
    """Start the background scheduler with configured interval."""
    global _current_interval
    _current_interval = settings.COLLECT_INTERVAL_MINUTES

    scheduler.add_job(
        collection_job,
        "interval",
        minutes=_current_interval,
        id="collection_job",
        replace_existing=True,
        max_instances=1,
    )
    if settings.ENABLE_REALTIME_SCAN:
        scheduler.add_job(
            scan_job,
            "interval",
            seconds=settings.SCAN_INTERVAL_SECONDS,
            id="scan_job",
            replace_existing=True,
            max_instances=1,
        )
    scheduler.start()
    logger.info(
        f"Scheduler started: full collect every {_current_interval}m"
        + (f", realtime scan every {settings.SCAN_INTERVAL_SECONDS}s" if settings.ENABLE_REALTIME_SCAN else "")
    )


def update_interval(minutes: int):
    """Update the collection interval at runtime."""
    global _current_interval
    _current_interval = minutes

    if scheduler.get_job("collection_job"):
        scheduler.reschedule_job(
            "collection_job",
            trigger="interval",
            minutes=minutes,
        )
        logger.info(f"Scheduler interval updated to {minutes} minutes")


def get_interval() -> int:
    """Get current collection interval."""
    return _current_interval


def stop_scheduler():
    """Stop the scheduler gracefully."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")

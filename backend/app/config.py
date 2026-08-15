"""Application configuration from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """App settings loaded from .env file."""

    # Telegram API credentials
    TG_API_ID: int = 0
    TG_API_HASH: str = ""

    # MRKT auth — preferred: Telegram WebApp initData string.
    # AuthService will exchange it at POST /api/v1/auth for a fresh token,
    # cache it in memory, and refresh automatically on 401/403.
    MRKT_INIT_DATA: str = ""
    # Optional static token (legacy fallback — bypasses /auth).
    MRKT_TOKEN: str = ""

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/mrkt.db"

    # Collector
    COLLECT_INTERVAL_MINUTES: int = 5
    # Max pages of the global saling feed to paginate (20 gifts/page).
    # Default high enough to cover the whole market; the loop stops when the
    # cursor is exhausted. Lower it to sample fewer gifts / speed up cycles.
    COLLECT_MAX_PAGES: int = 3000

    # Real-time scanner — a fast loop that polls the cheapest listings, detects
    # newly-listed gifts (id not seen before), analyzes them, and adds them.
    ENABLE_REALTIME_SCAN: bool = True
    SCAN_INTERVAL_SECONDS: int = 45
    SCAN_PAGES: int = 25  # cheapest 25*20 = 500 listings per scan

    # Vision AI
    ENABLE_VISION_AI: bool = False
    GEMINI_API_KEY: str = ""

    # Frontend
    FRONTEND_URL: str = "http://localhost:3000"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

"""SQLAlchemy async database setup for SQLite."""

import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from app.config import settings


# Ensure data directory exists
os.makedirs("data", exist_ok=True)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},  # SQLite specific
)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def init_db():
    """Create all tables on startup + lightweight column migrations."""
    from sqlalchemy import text
    from app import models  # noqa: F401 — import so models are registered
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Columns added to already-existing tables (create_all won't alter them).
        migrations = [
            "ALTER TABLE analysis_results ADD COLUMN is_beautiful_number BOOLEAN DEFAULT 0",
            "ALTER TABLE gifts ADD COLUMN first_seen_at DATETIME",
            "ALTER TABLE model_info ADD COLUMN palette TEXT DEFAULT ''",
        ]
        for stmt in migrations:
            try:
                await conn.execute(text(stmt))
            except Exception:
                pass  # column already exists


async def get_session() -> AsyncSession:
    """Dependency for FastAPI routes."""
    async with async_session() as session:
        yield session

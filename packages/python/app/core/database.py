"""Async SQLAlchemy 2.0 engine, session management, and declarative base."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


def _build_engine() -> AsyncEngine:
    settings = get_settings()
    url = settings.async_database_url
    kwargs: dict = {
        "echo": False,
        "pool_pre_ping": True,
    }
    if url.startswith("mysql+"):
        kwargs["pool_size"] = settings.db_pool_limit
        kwargs["max_overflow"] = 10
        kwargs["pool_recycle"] = 1800
    return create_async_engine(url, **kwargs)


engine: AsyncEngine = _build_engine()
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session for FastAPI dependencies."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Auto-create missing tables in non-production (matching TypeORM synchronize)."""
    settings = get_settings()
    if settings.is_production:
        return
    # Import models so metadata is populated before create_all
    import app.models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def dispose_db() -> None:
    await engine.dispose()

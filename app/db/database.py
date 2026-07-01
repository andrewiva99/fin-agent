"""Подключение к БД: async engine, фабрика сессий, инициализация схемы."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import Settings, get_settings
from app.db.models import Base

# Глобальные engine и фабрика сессий (инициализируются в init_db).
_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def _ensure_sqlite_dir(database_url: str) -> None:
    """Создать каталог под файл SQLite, если используется файловая БД."""
    marker = "sqlite+aiosqlite:///"
    if marker in database_url:
        path = database_url.split(marker, 1)[1]
        # ":memory:" и пустой путь — пропускаем
        if path and ":memory:" not in path:
            directory = os.path.dirname(path)
            if directory:
                os.makedirs(directory, exist_ok=True)


async def init_db(settings: Settings | None = None) -> None:
    """Создать engine, фабрику сессий и таблицы. Идемпотентно."""
    global _engine, _session_factory
    settings = settings or get_settings()

    if _engine is None:
        _ensure_sqlite_dir(settings.database_url)
        _engine = create_async_engine(settings.database_url, future=True)
        _session_factory = async_sessionmaker(
            _engine, expire_on_commit=False, class_=AsyncSession
        )

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Вернуть фабрику сессий (после init_db)."""
    if _session_factory is None:
        raise RuntimeError("БД не инициализирована: вызовите init_db() при старте приложения.")
    return _session_factory


@asynccontextmanager
async def session_scope() -> AsyncIterator[AsyncSession]:
    """Короткоживущая сессия с авто-commit/rollback. Удобно для инструментов агента."""
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def dispose_engine() -> None:
    """Закрыть пул соединений (для корректного завершения)."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_factory = None

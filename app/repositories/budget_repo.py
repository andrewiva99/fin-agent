"""Доступ к данным по бюджетам. Тонкий слой: только SQL, без бизнес-правил."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Budget


class BudgetRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def upsert(self, user_id: str, category: str, monthly_limit: float) -> Budget:
        """Вставить или обновить лимит по (user_id, category). Повтор = обновление, не дубль."""
        stmt = (
            sqlite_insert(Budget)
            .values(user_id=user_id, category=category, monthly_limit=monthly_limit)
            .on_conflict_do_update(
                index_elements=[Budget.user_id, Budget.category],
                set_={"monthly_limit": monthly_limit},
            )
        )
        await self.s.execute(stmt)
        await self.s.flush()
        return await self.get(user_id, category)  # type: ignore[return-value]

    async def get(self, user_id: str, category: str) -> Budget | None:
        stmt = select(Budget).where(
            Budget.user_id == user_id, Budget.category == category
        )
        result = await self.s.execute(stmt)
        return result.scalar_one_or_none()

    async def all_for_user(self, user_id: str) -> list[Budget]:
        stmt = select(Budget).where(Budget.user_id == user_id)
        result = await self.s.execute(stmt)
        return list(result.scalars().all())

"""Доступ к данным по расходам. Тонкий слой: только SQL, без бизнес-правил.

Все методы фильтруют по `user_id` — изоляция данных между пользователями.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Expense


class ExpenseRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.s = session

    async def add(
        self,
        user_id: str,
        amount: float,
        category: str,
        on_date: date,
        note: str | None = None,
    ) -> Expense:
        expense = Expense(
            user_id=user_id,
            amount=amount,
            category=category,
            date=on_date,
            note=note,
        )
        self.s.add(expense)
        await self.s.flush()  # получить id, не закрывая транзакцию
        await self.s.refresh(expense)
        return expense

    async def sum(
        self,
        user_id: str,
        category: str | None,
        date_from: date,
        date_to: date,
    ) -> float:
        stmt = select(func.coalesce(func.sum(Expense.amount), 0.0)).where(
            Expense.user_id == user_id,
            Expense.date >= date_from,
            Expense.date <= date_to,
        )
        if category is not None:
            stmt = stmt.where(Expense.category == category)
        result = await self.s.execute(stmt)
        return float(result.scalar_one())

    async def by_category(
        self,
        user_id: str,
        date_from: date,
        date_to: date,
    ) -> list[tuple[str, float]]:
        stmt = (
            select(Expense.category, func.coalesce(func.sum(Expense.amount), 0.0))
            .where(
                Expense.user_id == user_id,
                Expense.date >= date_from,
                Expense.date <= date_to,
            )
            .group_by(Expense.category)
            .order_by(func.sum(Expense.amount).desc())
        )
        result = await self.s.execute(stmt)
        return [(row[0], float(row[1])) for row in result.all()]

    async def categories(self, user_id: str) -> list[str]:
        stmt = (
            select(Expense.category)
            .where(Expense.user_id == user_id)
            .distinct()
            .order_by(Expense.category)
        )
        result = await self.s.execute(stmt)
        return [row[0] for row in result.all()]

    async def recategorize(
        self,
        user_id: str,
        src: str,
        dst: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> int:
        stmt = (
            update(Expense)
            .where(Expense.user_id == user_id, Expense.category == src)
            .values(category=dst)
        )
        if date_from is not None:
            stmt = stmt.where(Expense.date >= date_from)
        if date_to is not None:
            stmt = stmt.where(Expense.date <= date_to)
        result = await self.s.execute(stmt)
        return int(result.rowcount or 0)

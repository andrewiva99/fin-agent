"""Бизнес-логика по расходам: валидация, нормализация, правила.

Сервис не знает про LLM и про HTTP. Категории НЕ канонизируются словарём синонимов —
это делает агент (см. PLAN.md, 7 и 10.2); сервис лишь приводит к trim + lower (гигиена).
"""

from __future__ import annotations

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dates import parse_date
from app.domain.schemas import ExpenseOut, RecategorizeResult, SpendingOut
from app.repositories.expense_repo import ExpenseRepository


class ValidationError(ValueError):
    """Ошибка валидации входных данных (ожидаемая, не баг)."""


def _normalize_category(category: str) -> str:
    norm = (category or "").strip().lower()
    if not norm:
        raise ValidationError("не указана категория")
    return norm


class ExpenseService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = ExpenseRepository(session)

    async def add(
        self,
        user_id: str,
        amount: float,
        category: str,
        on_date: str | date | None = None,
        note: str | None = None,
    ) -> ExpenseOut:
        if amount is None:
            raise ValidationError("не указана сумма")
        if amount <= 0:
            raise ValidationError("сумма должна быть больше нуля")
        category = _normalize_category(category)
        on_date = parse_date(on_date)  # None → сегодня
        expense = await self.repo.add(user_id, float(amount), category, on_date, note)
        return ExpenseOut.model_validate(expense)

    async def query(
        self,
        user_id: str,
        category: str | None,
        date_from: str | date,
        date_to: str | date,
    ) -> SpendingOut:
        df = parse_date(date_from)
        dt = parse_date(date_to)
        cat = _normalize_category(category) if category else None
        total = await self.repo.sum(user_id, cat, df, dt)
        return SpendingOut(category=cat, date_from=df, date_to=dt, total=total)

    async def recategorize(
        self,
        user_id: str,
        src: str,
        dst: str,
        date_from: str | date | None = None,
        date_to: str | date | None = None,
    ) -> RecategorizeResult:
        src_n = _normalize_category(src)
        dst_n = _normalize_category(dst)
        df = parse_date(date_from) if date_from else None
        dt = parse_date(date_to) if date_to else None
        moved = await self.repo.recategorize(user_id, src_n, dst_n, df, dt)
        return RecategorizeResult(from_category=src_n, to_category=dst_n, moved=moved)

    async def categories(self, user_id: str) -> list[str]:
        return await self.repo.categories(user_id)

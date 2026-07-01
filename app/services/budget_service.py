"""Бизнес-логика по бюджетам. Бюджет — лимит на текущий календарный месяц."""

from __future__ import annotations

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dates import month_bounds
from app.domain.schemas import BudgetOut, BudgetStatus
from app.repositories.budget_repo import BudgetRepository
from app.repositories.expense_repo import ExpenseRepository
from app.services.expense_service import ValidationError, _normalize_category


class BudgetService:
    def __init__(self, session: AsyncSession) -> None:
        self.repo = BudgetRepository(session)
        self.expenses = ExpenseRepository(session)

    async def set(self, user_id: str, category: str, monthly_limit: float) -> BudgetOut:
        if monthly_limit is None or monthly_limit <= 0:
            raise ValidationError("лимит должен быть больше нуля")
        category = _normalize_category(category)
        budget = await self.repo.upsert(user_id, category, float(monthly_limit))
        return BudgetOut.model_validate(budget)

    async def status(
        self,
        user_id: str,
        category: str,
        today: date | None = None,
    ) -> BudgetStatus | None:
        """Статус бюджета по категории за текущий календарный месяц.

        Возвращает None, если бюджет на категорию не задан.
        """
        category = _normalize_category(category)
        budget = await self.repo.get(user_id, category)
        if budget is None:
            return None
        first, last = month_bounds(today or date.today())
        spent = await self.expenses.sum(user_id, category, first, last)
        remaining = budget.monthly_limit - spent
        return BudgetStatus(
            category=category,
            limit=budget.monthly_limit,
            spent=spent,
            remaining=remaining,
            over_budget=spent > budget.monthly_limit,
        )

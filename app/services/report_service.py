"""Сборка сводки за период — ТОЛЬКО факты. Текстовый совет формулирует модель поверх.

Бюджеты месячные, поэтому статус бюджета (over_budget/remaining) осмысленнее всего, когда
период отчёта = календарный месяц; агент обычно передаёт именно такой диапазон.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dates import parse_date
from app.domain.schemas import CategorySpending, ReportOut
from app.repositories.budget_repo import BudgetRepository
from app.repositories.expense_repo import ExpenseRepository


class ReportService:
    def __init__(self, session: AsyncSession) -> None:
        self.expenses = ExpenseRepository(session)
        self.budgets = BudgetRepository(session)

    async def build(
        self,
        user_id: str,
        date_from: str | date,
        date_to: str | date,
    ) -> ReportOut:
        df = parse_date(date_from)
        dt = parse_date(date_to)

        rows = await self.expenses.by_category(user_id, df, dt)
        budgets = {b.category: b.monthly_limit for b in await self.budgets.all_for_user(user_id)}

        by_category: list[CategorySpending] = []
        total = 0.0
        for category, spent in rows:
            total += spent
            limit = budgets.get(category)
            over = limit is not None and spent > limit
            remaining = (limit - spent) if limit is not None else None
            by_category.append(
                CategorySpending(
                    category=category,
                    spent=spent,
                    limit=limit,
                    over_budget=over,
                    remaining=remaining,
                )
            )

        return ReportOut(date_from=df, date_to=dt, total=total, by_category=by_category)

"""Доменные DTO (Pydantic) — то, что курсирует между слоями и отдаётся наружу.

Сервисы возвращают эти модели, а не ORM-объекты, чтобы слои данных и транспорта были развязаны.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class ExpenseOut(BaseModel):
    """Записанный расход."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: float
    category: str
    date: date
    note: str | None = None


class SpendingOut(BaseModel):
    """Результат подсчёта трат за период."""

    category: str | None  # None = по всем категориям
    date_from: date
    date_to: date
    total: float


class CategorySpending(BaseModel):
    """Траты по одной категории (строка отчёта)."""

    category: str
    spent: float
    limit: float | None = None  # месячный лимит, если задан
    over_budget: bool = False  # превышен ли лимит
    remaining: float | None = None  # остаток до лимита (может быть отрицательным)


class BudgetOut(BaseModel):
    """Заданный/обновлённый бюджет."""

    model_config = ConfigDict(from_attributes=True)

    category: str
    monthly_limit: float


class BudgetStatus(BaseModel):
    """Статус бюджета по категории за текущий месяц."""

    category: str
    limit: float
    spent: float
    remaining: float
    over_budget: bool


class ReportOut(BaseModel):
    """Сводка за период — только факты, текстовый совет формулирует модель поверх."""

    date_from: date
    date_to: date
    total: float
    by_category: list[CategorySpending] = Field(default_factory=list)


class RecategorizeResult(BaseModel):
    """Итог массового переноса трат между категориями."""

    from_category: str
    to_category: str
    moved: int  # сколько строк затронуто


class ActionTaken(BaseModel):
    """Один выполненный агентом вызов инструмента (для прозрачности/визуализации)."""

    tool: str
    args: dict = Field(default_factory=dict)


class ChatResponse(BaseModel):
    """Ответ агента пользователю + список совершённых действий."""

    reply: str
    actions: list[ActionTaken] = Field(default_factory=list)

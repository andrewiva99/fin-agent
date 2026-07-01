"""Утилиты для работы с датами и периодами."""

from __future__ import annotations

import calendar
from datetime import date


def parse_date(value: str | date | None, default: date | None = None) -> date:
    """Привести вход к `date`. Принимает date, строку ISO (YYYY-MM-DD) или None.

    None → `default` (или сегодня, если default не задан).
    """
    if value is None:
        return default or date.today()
    if isinstance(value, date):
        return value
    return date.fromisoformat(value.strip())


def month_bounds(d: date) -> tuple[date, date]:
    """Границы календарного месяца, в который попадает `d`: (1-е число, последнее число)."""
    first = d.replace(day=1)
    last_day = calendar.monthrange(d.year, d.month)[1]
    last = d.replace(day=last_day)
    return first, last

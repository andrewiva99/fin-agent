"""Инструменты агента — тонкие async-обёртки над сервисами.

Ключевое: `user_id` НЕ виден модели. Он инжектится в обход LLM через RunnableConfig
(параметр `config` LangChain подставляет сам и в схему для модели не включает), а значение
берётся из config["configurable"]["user_id"], которое кладёт runner. Модель заполняет только
бизнес-аргументы (сумма, категория, даты).

Инструменты создаются в замыкании build_tools(session_scope), чтобы захватить способ
открытия БД-сессии (по умолчанию — глобальный session_scope; в тестах можно подменить).
"""

from __future__ import annotations

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from app.core.logging import get_logger
from app.db.database import session_scope as default_session_scope
from app.services.budget_service import BudgetService
from app.services.expense_service import ExpenseService, ValidationError
from app.services.report_service import ReportService

log = get_logger("agent.tools")


def _user_id(config: RunnableConfig | None) -> str:
    """Достать user_id из конфига графа. Его кладёт runner, модель к нему доступа не имеет."""
    try:
        return config["configurable"]["user_id"]  # type: ignore[index]
    except (TypeError, KeyError) as exc:
        raise ValueError("во время выполнения не передан user_id") from exc


def build_tools(session_scope=default_session_scope):
    """Собрать список инструментов агента, замыкая способ открытия БД-сессии."""

    @tool
    async def add_expense(
        amount: float,
        category: str,
        date: str | None = None,
        note: str | None = None,
        config: RunnableConfig = None,
    ) -> dict:
        """Записать расход в БД.

        amount — сумма в рублях (> 0). category — категория траты. date — дата YYYY-MM-DD,
        если не указана, берётся сегодня. note — необязательный комментарий.
        """
        try:
            user_id = _user_id(config)
            async with session_scope() as s:
                res = await ExpenseService(s).add(user_id, amount, category, date, note)
            log.info("add_expense user=%s -> %s", user_id, res.model_dump())
            return res.model_dump(mode="json")
        except ValidationError as e:
            return {"error": str(e)}
        except Exception as e:  # noqa: BLE001
            log.exception("add_expense failed")
            return {"error": f"внутренняя ошибка: {e}"}

    @tool
    async def query_spending(
        date_from: str,
        date_to: str,
        category: str | None = None,
        config: RunnableConfig = None,
    ) -> dict:
        """Посчитать сумму трат за период [date_from, date_to] (даты YYYY-MM-DD).

        category — необязательный фильтр по категории; без неё — сумма по всем категориям.
        """
        try:
            user_id = _user_id(config)
            async with session_scope() as s:
                res = await ExpenseService(s).query(user_id, category, date_from, date_to)
            return res.model_dump(mode="json")
        except ValidationError as e:
            return {"error": str(e)}
        except Exception as e:  # noqa: BLE001
            log.exception("query_spending failed")
            return {"error": f"внутренняя ошибка: {e}"}

    @tool
    async def set_budget(
        category: str,
        monthly_limit: float,
        config: RunnableConfig = None,
    ) -> dict:
        """Задать или обновить месячный бюджет (лимит в рублях) для категории."""
        try:
            user_id = _user_id(config)
            async with session_scope() as s:
                res = await BudgetService(s).set(user_id, category, monthly_limit)
            log.info("set_budget user=%s -> %s", user_id, res.model_dump())
            return res.model_dump(mode="json")
        except ValidationError as e:
            return {"error": str(e)}
        except Exception as e:  # noqa: BLE001
            log.exception("set_budget failed")
            return {"error": f"внутренняя ошибка: {e}"}

    @tool
    async def recategorize(
        from_category: str,
        to_category: str,
        date_from: str | None = None,
        date_to: str | None = None,
        config: RunnableConfig = None,
    ) -> dict:
        """Массово перенести траты из одной категории в другую.

        Опционально ограничить периодом [date_from, date_to] (даты YYYY-MM-DD).
        Возвращает количество перенесённых записей.
        """
        try:
            user_id = _user_id(config)
            async with session_scope() as s:
                res = await ExpenseService(s).recategorize(
                    user_id, from_category, to_category, date_from, date_to
                )
            log.info("recategorize user=%s -> %s", user_id, res.model_dump())
            return res.model_dump(mode="json")
        except ValidationError as e:
            return {"error": str(e)}
        except Exception as e:  # noqa: BLE001
            log.exception("recategorize failed")
            return {"error": f"внутренняя ошибка: {e}"}

    @tool
    async def generate_report(
        date_from: str,
        date_to: str,
        config: RunnableConfig = None,
    ) -> dict:
        """Собрать сводку за период [date_from, date_to]: траты по категориям и статус бюджетов.

        Возвращает факты (числа). Текстовый совет формулируй сам поверх этих данных.
        """
        try:
            user_id = _user_id(config)
            async with session_scope() as s:
                res = await ReportService(s).build(user_id, date_from, date_to)
            return res.model_dump(mode="json")
        except ValidationError as e:
            return {"error": str(e)}
        except Exception as e:  # noqa: BLE001
            log.exception("generate_report failed")
            return {"error": f"внутренняя ошибка: {e}"}

    @tool
    async def list_categories(config: RunnableConfig = None) -> dict:
        """Вернуть список существующих категорий пользователя.

        Используй перед записью/переносом, чтобы переиспользовать существующую категорию
        и не плодить почти-дубли.
        """
        try:
            user_id = _user_id(config)
            async with session_scope() as s:
                cats = await ExpenseService(s).categories(user_id)
            return {"categories": cats}
        except Exception as e:  # noqa: BLE001
            log.exception("list_categories failed")
            return {"error": f"внутренняя ошибка: {e}"}

    return [
        add_expense,
        query_spending,
        set_budget,
        recategorize,
        generate_report,
        list_categories,
    ]

"""Сборка агента (LangGraph prebuilt) — цикл «модель ↔ инструменты» из коробки."""

from __future__ import annotations

from langchain.agents import create_agent

from app.agent.llm import build_llm
from app.agent.prompt import build_prompt_middleware
from app.agent.tools import build_tools
from app.core.config import Settings


def build_agent(settings: Settings, checkpointer, session_scope=None):
    """Создать агента (LangChain create_agent) с циклом «модель ↔ инструменты».

    checkpointer — AsyncSqliteSaver (персистентность диалога); открывается в lifespan
    приложения и передаётся сюда уже «живым».
    session_scope — способ открытия БД-сессии для инструментов (по умолчанию глобальный).
    Системный промпт с актуальной датой даёт middleware (см. prompt.py).
    """
    llm = build_llm(settings)
    tools = build_tools(session_scope) if session_scope is not None else build_tools()
    return create_agent(
        model=llm,
        tools=tools,
        middleware=[build_prompt_middleware()],
        checkpointer=checkpointer,
    )

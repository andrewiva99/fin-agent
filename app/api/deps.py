"""Зависимости FastAPI (DI)."""

from __future__ import annotations

from fastapi import Header, Request

from app.agent.runner import AgentRunner


def get_agent_runner(request: Request) -> AgentRunner:
    """Синглтон AgentRunner, созданный в lifespan приложения."""
    return request.app.state.agent_runner


def get_current_user(x_user_id: str | None = Header(default=None)) -> str:
    """Идентификатор пользователя из хедера X-User-Id.

    Заглушка аутентификации для воркшопа: контракт не изменится при появлении JWT —
    поменяется только реализация этой зависимости. Если хедера нет — демо-пользователь.
    """
    return x_user_id or "demo-user"

"""Чат с агентом и история диалога."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.agent.runner import AgentRunner
from app.api.deps import get_agent_runner, get_current_user
from app.api.schemas import ChatReply, ChatRequest, HistoryItem, HistoryReply

router = APIRouter()


@router.post("/chat", response_model=ChatReply)
async def chat(
    body: ChatRequest,
    user_id: str = Depends(get_current_user),
    runner: AgentRunner = Depends(get_agent_runner),
) -> ChatReply:
    """Отправить реплику агенту. user_id берётся из X-User-Id, не из тела запроса."""
    resp = await runner.chat(user_id, body.session_id, body.message)
    return ChatReply(reply=resp.reply, actions=resp.actions)


@router.get("/sessions/{session_id}/history", response_model=HistoryReply)
async def history(
    session_id: str,
    user_id: str = Depends(get_current_user),
    runner: AgentRunner = Depends(get_agent_runner),
) -> HistoryReply:
    """История диалога. Изолирована по пользователю (thread_id включает user_id)."""
    items = await runner.history(user_id, session_id)
    return HistoryReply(
        session_id=session_id,
        messages=[HistoryItem(**m) for m in items],
    )

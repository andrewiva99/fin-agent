"""DTO транспортного слоя (HTTP)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.schemas import ActionTaken


class ChatRequest(BaseModel):
    session_id: str = Field(..., description="Идентификатор диалога (для истории)")
    message: str = Field(..., min_length=1, description="Реплика пользователя")


class ChatReply(BaseModel):
    reply: str
    actions: list[ActionTaken] = Field(default_factory=list)


class HistoryItem(BaseModel):
    role: str
    content: str


class HistoryReply(BaseModel):
    session_id: str
    messages: list[HistoryItem] = Field(default_factory=list)

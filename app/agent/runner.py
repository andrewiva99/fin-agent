"""AgentRunner — фасад над графом. Единая точка входа для всех клиентов (CLI, HTTP).

Кладёт в конфиг две разные вещи:
- thread_id = session_id — идентификатор диалога (история через checkpointer);
- user_id — владелец данных (изоляция + инъекция в инструменты в обход модели).
"""

from __future__ import annotations

from langchain_core.messages import AIMessage, HumanMessage

from app.domain.schemas import ActionTaken, ChatResponse

# Лимит шагов агента — защита от зацикливания в цепочке вызовов инструментов.
RECURSION_LIMIT = 25


def _thread_id(user_id: str, session_id: str) -> str:
    """Ключ диалога для checkpointer. Включает user_id — историю видит только её владелец."""
    return f"{user_id}::{session_id}"


class AgentRunner:
    def __init__(self, agent) -> None:
        self.agent = agent

    def _config(self, user_id: str, session_id: str) -> dict:
        return {
            "configurable": {
                "thread_id": _thread_id(user_id, session_id),  # история (checkpointer)
                "user_id": user_id,  # изоляция данных + инъекция в tools
            },
            "recursion_limit": RECURSION_LIMIT,
        }

    async def chat(self, user_id: str, session_id: str, message: str) -> ChatResponse:
        result = await self.agent.ainvoke(
            {"messages": [{"role": "user", "content": message}]},
            self._config(user_id, session_id),
        )
        # result["messages"] — вся история из чекпойнтера; берём только текущий ход
        # (сообщения после последней реплики пользователя), иначе действия задвоятся.
        turn = _current_turn(result["messages"])
        return ChatResponse(reply=_final_text(turn), actions=_collect_actions(turn))

    async def history(self, user_id: str, session_id: str) -> list[dict]:
        """Вернуть историю диалога (user/assistant реплики) из checkpointer."""
        state = await self.agent.aget_state(self._config(user_id, session_id))
        messages = state.values.get("messages", []) if state and state.values else []
        out: list[dict] = []
        for msg in messages:
            if isinstance(msg, HumanMessage):
                out.append({"role": "user", "content": msg.content})
            elif isinstance(msg, AIMessage):
                text = _message_text(msg)
                if text:
                    out.append({"role": "assistant", "content": text})
        return out


def _current_turn(messages: list) -> list:
    """Сообщения текущего хода: всё после последней реплики пользователя (HumanMessage)."""
    start = 0
    for i, msg in enumerate(messages):
        if isinstance(msg, HumanMessage):
            start = i
    return messages[start:]


def _message_text(msg: AIMessage) -> str:
    """Текст AIMessage. content бывает строкой или списком блоков (зависит от провайдера)."""
    if isinstance(msg.content, str):
        return msg.content.strip()
    if isinstance(msg.content, list):
        return "".join(
            b.get("text", "") for b in msg.content if isinstance(b, dict)
        ).strip()
    return ""


def _final_text(messages) -> str:
    """Текст последнего ответа ассистента."""
    for msg in reversed(messages):
        if isinstance(msg, AIMessage):
            text = _message_text(msg)
            if text:
                return text
    return ""


def _collect_actions(messages) -> list[ActionTaken]:
    """Список выполненных инструментов (по tool_calls в сообщениях ассистента)."""
    actions: list[ActionTaken] = []
    for msg in messages:
        for call in getattr(msg, "tool_calls", None) or []:
            actions.append(ActionTaken(tool=call["name"], args=call.get("args", {})))
    return actions

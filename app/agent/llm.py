"""Фабрика LLM — универсальная. Тройка url / key / model берётся из окружения.

Работает с любым OpenAI-совместимым эндпоинтом: задаёте LLM_BASE_URL, LLM_API_KEY, LLM_MODEL —
код не меняется. Для облачных провайдеров (anthropic/openai) base_url можно не указывать.
"""

from __future__ import annotations

from langchain.chat_models import init_chat_model

from app.core.config import Settings


def build_llm(settings: Settings):
    """Создать модель чата по настройкам (.env: LLM_PROVIDER / LLM_MODEL / LLM_BASE_URL / LLM_API_KEY)."""
    kwargs: dict = {
        "model_provider": settings.llm_provider,
        "temperature": settings.llm_temperature,
    }
    if settings.llm_api_key:
        kwargs["api_key"] = settings.llm_api_key
    if settings.llm_base_url:
        kwargs["base_url"] = settings.llm_base_url  # кастомный OpenAI-совместимый эндпоинт

    return init_chat_model(settings.llm_model, **kwargs)

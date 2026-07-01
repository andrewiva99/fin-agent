"""Конфигурация приложения — единственный источник настроек.

Все значения читаются из окружения / `.env`. LLM-провайдер и модель тоже вынесены сюда:
их смена не требует правки кода.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- LLM (универсальная тройка url / key / model выносится в окружение) ---
    # Подходит для любого OpenAI-совместимого эндпоинта (в т.ч. self-hosted gpt-oss).
    llm_provider: str = "openai"  # openai | anthropic | ...
    llm_model: str = "gpt-oss-120b"
    llm_base_url: str | None = None  # базовый URL API (например, https://api.neuraldeep.ru/v1)
    llm_api_key: str | None = None  # ключ доступа к эндпоинту
    llm_temperature: float = 0.0

    # --- Данные ---
    database_url: str = "sqlite+aiosqlite:///./data/expenses.db"
    checkpoint_db: str = "./data/checkpoints.sqlite"

    # --- Сервис ---
    app_env: str = "dev"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Кэшированный синглтон настроек (для DI и прямого вызова)."""
    return Settings()

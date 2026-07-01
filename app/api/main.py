"""FastAPI-приложение — HTTP-интерфейс, к которому подключится фронтенд."""

from __future__ import annotations

from contextlib import AsyncExitStack, asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.agent.graph import build_agent
from app.agent.runner import AgentRunner
from app.api.routes import chat, health
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.db.database import dispose_engine, init_db

log = get_logger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Старт: окружение, БД, чекпойнтер, агент. Остановка: закрытие ресурсов."""
    load_dotenv()
    settings = get_settings()
    setup_logging(settings.log_level)
    await init_db(settings)

    async with AsyncExitStack() as stack:
        # Чекпойнтер живёт всё время работы приложения.
        saver = await stack.enter_async_context(
            AsyncSqliteSaver.from_conn_string(settings.checkpoint_db)
        )
        agent = build_agent(settings, saver)
        app.state.agent_runner = AgentRunner(agent)
        log.info("Агент готов (provider=%s model=%s)", settings.llm_provider, settings.llm_model)
        try:
            yield
        finally:
            await dispose_engine()


def create_app() -> FastAPI:
    app = FastAPI(title="Финансовый ассистент", version="0.1.0", lifespan=lifespan)
    app.include_router(health.router)
    app.include_router(chat.router)

    @app.exception_handler(Exception)
    async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
        """Не отдаём трейсбек наружу — логируем и возвращаем аккуратный JSON."""
        log.exception("Необработанная ошибка на %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={"error": "internal_error", "detail": "Внутренняя ошибка сервера"},
        )

    return app


app = create_app()

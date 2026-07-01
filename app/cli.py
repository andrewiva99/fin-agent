"""Терминальный REPL-клиент. Тот же AgentRunner, что и за HTTP, только без сервера.

Запуск:  finagent   (или  python -m app.cli)
"""

from __future__ import annotations

import asyncio
import sys

from dotenv import load_dotenv
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.agent.graph import build_agent
from app.agent.runner import AgentRunner
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.database import dispose_engine, init_db

CLI_USER = "cli-user"
CLI_SESSION = "cli-session"

HELP = "Команды: /exit — выход, /help — помощь. Просто пишите запрос на русском."


def _print_actions(actions) -> None:
    """Показать «мозг» агента — какие инструменты он вызвал."""
    for a in actions:
        args = ", ".join(f"{k}={v}" for k, v in a.args.items() if v is not None)
        print(f"   \033[2m↳ {a.tool}({args})\033[0m")


async def run() -> None:
    load_dotenv()
    settings = get_settings()
    setup_logging(settings.log_level)
    await init_db(settings)

    print("Финансовый ассистент. " + HELP)
    async with AsyncSqliteSaver.from_conn_string(settings.checkpoint_db) as saver:
        agent = build_agent(settings, saver)
        runner = AgentRunner(agent)
        try:
            while True:
                try:
                    text = input("\n> ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    break
                if not text:
                    continue
                if text in ("/exit", "/quit"):
                    break
                if text == "/help":
                    print(HELP)
                    continue

                resp = await runner.chat(CLI_USER, CLI_SESSION, text)
                _print_actions(resp.actions)
                print(resp.reply or "(пустой ответ)")
        finally:
            await dispose_engine()
    print("Пока!")


def main() -> None:
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()

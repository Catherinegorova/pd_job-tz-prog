from __future__ import annotations

import asyncio
import logging
import threading

import uvicorn
from aiogram import Bot, Dispatcher

from app.api import create_app
from app.bot.handlers import build_router
from app.clients.records_client import RecordsClient
from app.config import ConfigError, load_settings
from app.logging_config import configure_logging
from app.services.search_service import SearchService
from app.storage.repository import HistoryRepository

logger = logging.getLogger(__name__)


def main() -> None:
    try:
        settings = load_settings()
    except ConfigError as exc:
        raise SystemExit(f"Configuration error: {exc}") from exc

    configure_logging(settings.log_level)

    repository = HistoryRepository(settings.db_path)
    records_client = RecordsClient(settings.records_url, timeout=settings.source_timeout)
    service = SearchService(records_client, repository)

    api_app = create_app(repository)
    server = uvicorn.Server(
        uvicorn.Config(
            api_app,
            host=settings.api_host,
            port=settings.api_port,
            log_level=settings.log_level.lower(),
        )
    )
    server_thread = threading.Thread(target=server.run, name="api-server", daemon=True)
    server_thread.start()

    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher()
    dispatcher.include_router(build_router(service))

    async def run_bot() -> None:
        try:
            await dispatcher.start_polling(bot)
        finally:
            await bot.session.close()
            records_client.close()

    try:
        asyncio.run(run_bot())
    finally:
        server.should_exit = True
        server_thread.join(timeout=5)

    logger.info("service_stopped", extra={"event": "service_stopped"})


if __name__ == "__main__":
    main()

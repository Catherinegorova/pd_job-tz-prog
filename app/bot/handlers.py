from __future__ import annotations

import asyncio

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.services.search_service import HELP_TEXT, START_TEXT, SearchService


async def send_start(message: Message) -> None:
    await message.answer(START_TEXT)


async def send_help(message: Message) -> None:
    await message.answer(HELP_TEXT)


async def handle_unsupported_message(message: Message) -> None:
    await message.answer(HELP_TEXT)


async def handle_text_message(message: Message, service: SearchService) -> None:
    raw_text = message.text or ""
    if not raw_text.strip():
        await message.answer(HELP_TEXT)
        return

    user_id = message.from_user.id if message.from_user is not None else None
    outcome = await asyncio.to_thread(
        service.process_query,
        user_id=user_id,
        text=raw_text,
    )
    await message.answer(outcome.reply_text)


def build_router(service: SearchService) -> Router:
    router = Router(name="search")

    router.message.register(send_start, CommandStart())
    router.message.register(send_help, Command("help"))

    @router.message(F.text)
    async def text_handler(message: Message) -> None:
        await handle_text_message(message, service)

    @router.message()
    async def unsupported_handler(message: Message) -> None:
        await handle_unsupported_message(message)

    return router

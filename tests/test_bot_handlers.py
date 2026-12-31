from __future__ import annotations

import asyncio
from unittest.mock import Mock

from app.bot.handlers import handle_text_message, send_help, send_start
from app.clients.records_client import RecordsClient
from app.models import Result
from app.services.search_service import SearchService


class FakeUser:
    def __init__(self, user_id: int = 42) -> None:
        self.id = user_id


class FakeMessage:
    def __init__(self, text: str | None, user_id: int = 42) -> None:
        self.text = text
        self.from_user = FakeUser(user_id)
        self.replies: list[str] = []

    async def answer(self, text: str) -> None:
        self.replies.append(text)


def test_start_and_help_reply_with_help_text():
    message = FakeMessage("/start")

    asyncio.run(send_start(message))
    asyncio.run(send_help(message))

    assert len(message.replies) == 2
    assert "EX-001" in message.replies[0]
    assert "EX-001" in message.replies[1]


def test_text_message_uses_service_and_answers_with_actual_values(repository, record):
    client = Mock(spec=RecordsClient)
    client.find_by_id.return_value = record
    service = SearchService(client, repository)
    message = FakeMessage("EX-001", user_id=77)

    asyncio.run(handle_text_message(message, service))

    assert len(message.replies) == 1
    assert record.title in message.replies[0]
    entries = repository.list_all()
    assert len(entries) == 1
    assert entries[0].user_id == 77
    assert entries[0].result is Result.FOUND


def test_whitespace_message_returns_help_without_history(repository):
    client = Mock(spec=RecordsClient)
    service = SearchService(client, repository)
    message = FakeMessage("   ")

    asyncio.run(handle_text_message(message, service))

    assert len(message.replies) == 1
    assert "EX-001" in message.replies[0]
    client.find_by_id.assert_not_called()
    assert repository.list_all() == []

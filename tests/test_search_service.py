from __future__ import annotations

from unittest.mock import Mock

import pytest

from app.clients.records_client import DataSourceError, RecordsClient
from app.models import Result
from app.services.search_service import ERROR_TEXT, SearchService


def make_service(repository, client):
    return SearchService(client, repository)


def test_found_returns_actual_values_and_saves_history(repository, record):
    client = Mock(spec=RecordsClient)
    client.find_by_id.return_value = record
    service = make_service(repository, client)

    outcome = service.process_query(user_id=42, text=" ex-001 ")

    assert outcome.result is Result.FOUND
    assert outcome.requested_id == "EX-001"
    for expected_value in (
        record.id,
        record.title,
        record.category,
        record.epoch,
        record.hall,
        record.description,
    ):
        assert expected_value in outcome.reply_text

    client.find_by_id.assert_called_once_with("EX-001")

    entries = repository.list_all()
    assert len(entries) == 1
    entry = entries[0]
    assert entry.user_id == 42
    assert entry.request_text == " ex-001 "
    assert entry.requested_id == "EX-001"
    assert entry.result is Result.FOUND
    assert entry.response_text == outcome.reply_text
    assert entry.created_at.endswith("Z")
    assert outcome.history_id == entry.id


def test_not_found_returns_clear_message_and_saves_history(repository):
    client = Mock(spec=RecordsClient)
    client.find_by_id.return_value = None
    service = make_service(repository, client)

    outcome = service.process_query(user_id=7, text="EX-999")

    assert outcome.result is Result.NOT_FOUND
    assert "EX-999" in outcome.reply_text
    assert "не найден" in outcome.reply_text.lower()

    entries = repository.list_all()
    assert len(entries) == 1
    assert entries[0].result is Result.NOT_FOUND
    assert entries[0].requested_id == "EX-999"


def test_source_error_saves_error_and_returns_graceful_message(repository):
    client = Mock(spec=RecordsClient)
    client.find_by_id.side_effect = DataSourceError("source is unavailable")
    service = make_service(repository, client)

    outcome = service.process_query(user_id=9, text="EX-001")

    assert outcome.result is Result.ERROR
    assert outcome.reply_text == ERROR_TEXT
    assert "Traceback" not in outcome.reply_text

    entries = repository.list_all()
    assert len(entries) == 1
    assert entries[0].result is Result.ERROR
    assert entries[0].response_text == ERROR_TEXT


@pytest.mark.parametrize(
    ("raw_text", "normalized"),
    [
        ("ex-001", "EX-001"),
        ("  EX-002  ", "EX-002"),
        ("Ex-010\n", "EX-010"),
    ],
)
def test_process_query_normalizes_requested_id(repository, raw_text, normalized):
    client = Mock(spec=RecordsClient)
    client.find_by_id.return_value = None
    service = make_service(repository, client)

    outcome = service.process_query(user_id=1, text=raw_text)

    assert outcome.requested_id == normalized
    client.find_by_id.assert_called_once_with(normalized)
    assert repository.list_all()[0].requested_id == normalized


def test_empty_text_is_rejected(repository):
    client = Mock(spec=RecordsClient)
    service = make_service(repository, client)

    with pytest.raises(ValueError):
        service.process_query(user_id=1, text="   ")

    client.find_by_id.assert_not_called()
    assert repository.list_all() == []

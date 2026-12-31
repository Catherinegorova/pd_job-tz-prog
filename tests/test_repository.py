from __future__ import annotations

from app.models import Result
from app.storage.repository import HistoryRepository


def test_history_survives_new_repository_instance(tmp_path):
    db_path = str(tmp_path / "history.db")
    repository = HistoryRepository(db_path)

    created = repository.add(
        user_id=7,
        request_text="EX-001",
        requested_id="EX-001",
        result=Result.FOUND,
        response_text="Экспонат EX-001",
        created_at="2026-01-15T12:00:00Z",
    )

    restarted_repository = HistoryRepository(db_path)

    assert restarted_repository.get(created.id) == created
    assert restarted_repository.list_all() == [created]


def test_unknown_request_returns_none(repository):
    assert repository.get(999) is None


def test_list_all_returns_entries_in_id_order(repository):
    first = repository.add(
        user_id=1,
        request_text="EX-001",
        requested_id="EX-001",
        result=Result.FOUND,
        response_text="ok",
    )
    second = repository.add(
        user_id=1,
        request_text="EX-999",
        requested_id="EX-999",
        result=Result.NOT_FOUND,
        response_text="not found",
    )

    entries = repository.list_all()

    assert [entry.id for entry in entries] == [first.id, second.id]
    assert entries[0].result is Result.FOUND
    assert entries[1].result is Result.NOT_FOUND
    assert first.id < second.id

from __future__ import annotations

import asyncio

import httpx
import pytest

from app.api import create_app
from app.models import Result


class ApiClient:
    """Minimal sync wrapper around FastAPI ASGI app for tests."""

    def __init__(self, app) -> None:
        self._app = app

    def get(self, path: str) -> httpx.Response:
        return asyncio.run(self._get(path))

    async def _get(self, path: str) -> httpx.Response:
        transport = httpx.ASGITransport(app=self._app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            return await client.get(path)


@pytest.fixture
def client(repository) -> ApiClient:
    return ApiClient(create_app(repository))


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_history_returns_saved_entries(client, repository):
    first = repository.add(
        user_id=42,
        request_text="EX-001",
        requested_id="EX-001",
        result=Result.FOUND,
        response_text="Экспонат EX-001",
        created_at="2026-01-15T12:00:00Z",
    )
    second = repository.add(
        user_id=42,
        request_text="EX-999",
        requested_id="EX-999",
        result=Result.NOT_FOUND,
        response_text="Не найден",
        created_at="2026-01-15T12:01:00Z",
    )

    response = client.get("/history")

    assert response.status_code == 200
    payload = response.json()
    assert [item["id"] for item in payload] == [first.id, second.id]
    assert payload[0]["requestedId"] == "EX-001"
    assert payload[0]["result"] == "FOUND"
    assert payload[0]["createdAt"] == "2026-01-15T12:00:00Z"
    assert payload[1]["result"] == "NOT_FOUND"


def test_get_request_returns_single_entry(client, repository):
    entry = repository.add(
        user_id=5,
        request_text="EX-002",
        requested_id="EX-002",
        result=Result.FOUND,
        response_text="Экспонат EX-002",
    )

    response = client.get(f"/requests/{entry.id}")

    assert response.status_code == 200
    payload = response.json()
    assert payload["id"] == entry.id
    assert payload["userId"] == 5
    assert payload["requestedId"] == "EX-002"
    assert payload["result"] == "FOUND"


def test_unknown_request_returns_404(client):
    response = client.get("/requests/999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Request not found"}

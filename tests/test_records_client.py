from __future__ import annotations

import json

import httpx
import pytest

from app.clients.records_client import DataSourceError, RecordsClient


def make_client(handler) -> RecordsClient:
    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    return RecordsClient(
        "http://source.test/records.json",
        timeout=1.0,
        client=http_client,
    )


def test_fetch_records_uses_http_and_parses_payload(records_payload):
    seen_requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        return httpx.Response(200, json=records_payload)

    records = make_client(handler).fetch_records()

    assert len(records) == 2
    assert records[0].id == "EX-001"
    assert records[0].title == "Самовар тульский"
    assert len(seen_requests) == 1
    assert seen_requests[0].method == "GET"
    assert str(seen_requests[0].url) == "http://source.test/records.json"


def test_find_by_id_fetches_over_http_and_normalizes_query(records_payload):
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json=records_payload)

    client = make_client(handler)
    found = client.find_by_id(" ex-002 ")

    assert found is not None
    assert found.id == "EX-002"
    assert found.title == "Прялка расписная"
    assert len(calls) == 1


def test_find_by_id_returns_none_for_unknown_record(records_payload):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=records_payload)

    assert make_client(handler).find_by_id("EX-999") is None


@pytest.mark.parametrize("status_code", [404, 500, 503])
def test_fetch_records_raises_on_http_error(status_code):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, text="error")

    with pytest.raises(DataSourceError):
        make_client(handler).fetch_records()


@pytest.mark.parametrize(
    "payload",
    [
        {"items": []},
        {"records": "not-a-list"},
        {"records": [{"id": "EX-001"}]},
        [{"id": "EX-001"}],
    ],
)
def test_fetch_records_raises_on_invalid_payload(payload):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    with pytest.raises(DataSourceError):
        make_client(handler).fetch_records()


def test_fetch_records_raises_on_invalid_json():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not json", headers={"content-type": "application/json"})

    with pytest.raises(DataSourceError):
        make_client(handler).fetch_records()


def test_fetch_records_raises_on_network_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    with pytest.raises(DataSourceError):
        make_client(handler).fetch_records()


def test_fetch_records_raises_on_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    with pytest.raises(DataSourceError):
        make_client(handler).fetch_records()

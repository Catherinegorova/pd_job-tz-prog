from __future__ import annotations

import logging
import time

import httpx

from app.models import Record

logger = logging.getLogger(__name__)


class DataSourceError(RuntimeError):
    """Raised when the external records source cannot be read or parsed."""


class RecordsClient:
    """Fetches the records catalog over HTTP. Never reads local files directly."""

    def __init__(
        self,
        records_url: str,
        timeout: float = 5.0,
        *,
        client: httpx.Client | None = None,
        logger_: logging.Logger | None = None,
    ) -> None:
        self._records_url = records_url
        self._owns_client = client is None
        self._client = client or httpx.Client(timeout=timeout)
        self._logger = logger_ or logger

    def fetch_records(self) -> list[Record]:
        started = time.perf_counter()
        try:
            response = self._client.get(self._records_url)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            self._logger.warning(
                "source_fetch_failed",
                extra={
                    "event": "source_fetch_failed",
                    "error": exc.__class__.__name__,
                    "duration_ms": duration_ms,
                },
            )
            raise DataSourceError(
                f"records source request failed: {exc.__class__.__name__}"
            ) from exc

        try:
            payload = response.json()
        except ValueError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            self._logger.warning(
                "source_fetch_failed",
                extra={
                    "event": "source_fetch_failed",
                    "error": "invalid_json",
                    "duration_ms": duration_ms,
                },
            )
            raise DataSourceError("records source returned invalid JSON") from exc

        try:
            records = self._parse_payload(payload)
        except ValueError as exc:
            duration_ms = int((time.perf_counter() - started) * 1000)
            self._logger.warning(
                "source_fetch_failed",
                extra={
                    "event": "source_fetch_failed",
                    "error": "invalid_payload",
                    "duration_ms": duration_ms,
                },
            )
            raise DataSourceError(str(exc)) from exc

        duration_ms = int((time.perf_counter() - started) * 1000)
        self._logger.info(
            "source_fetched",
            extra={
                "event": "source_fetched",
                "status": response.status_code,
                "records_count": len(records),
                "duration_ms": duration_ms,
            },
        )
        return records

    def find_by_id(self, record_id: str) -> Record | None:
        normalized_id = record_id.strip().upper()
        if not normalized_id:
            return None
        for record in self.fetch_records():
            if record.id == normalized_id:
                return record
        return None

    @staticmethod
    def _parse_payload(payload: object) -> list[Record]:
        if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
            raise ValueError("records source payload must contain a 'records' list")
        return [Record.from_dict(item) for item in payload["records"]]

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

from __future__ import annotations

import logging

from app.clients.records_client import DataSourceError, RecordsClient
from app.models import Record, Result, SearchOutcome
from app.storage.repository import HistoryRepository

START_TEXT = (
    "Привет! Я справочник экспонатов музея. "
    "Отправьте идентификатор, например EX-001, и я найду запись."
)
HELP_TEXT = (
    "Отправьте идентификатор экспоната, например EX-001.\n"
    "Команды: /start — приветствие, /help — справка."
)
NOT_FOUND_TEXT = (
    "Экспонат с идентификатором {requested_id} не найден. "
    "Проверьте номер и попробуйте ещё раз."
)
ERROR_TEXT = "Не удалось получить данные из справочника. Попробуйте позже."


def format_record(record: Record) -> str:
    return (
        f"Экспонат {record.id}\n"
        f"Название: {record.title}\n"
        f"Категория: {record.category}\n"
        f"Эпоха: {record.epoch}\n"
        f"Зал: {record.hall}\n"
        f"Описание: {record.description}"
    )


class SearchService:
    """Core search logic independent of Telegram and the HTTP API."""

    def __init__(
        self,
        records_client: RecordsClient,
        repository: HistoryRepository,
        logger_: logging.Logger | None = None,
    ) -> None:
        self._client = records_client
        self._repository = repository
        self._logger = logger_ or logging.getLogger(__name__)

    @staticmethod
    def normalize_id(text: str) -> str:
        return text.strip().upper()

    def process_query(self, *, user_id: int | None, text: str) -> SearchOutcome:
        requested_id = self.normalize_id(text)
        if not requested_id:
            raise ValueError("request text must not be empty")

        try:
            record = self._client.find_by_id(requested_id)
        except DataSourceError as exc:
            result = Result.ERROR
            reply_text = ERROR_TEXT
            self._logger.warning(
                "query_failed",
                extra={
                    "event": "query_failed",
                    "user_id": user_id,
                    "requested_id": requested_id,
                    "result": result.value,
                    "error": str(exc),
                },
            )
        else:
            if record is None:
                result = Result.NOT_FOUND
                reply_text = NOT_FOUND_TEXT.format(requested_id=requested_id)
            else:
                result = Result.FOUND
                reply_text = format_record(record)
            self._logger.info(
                "query_processed",
                extra={
                    "event": "query_processed",
                    "user_id": user_id,
                    "requested_id": requested_id,
                    "result": result.value,
                },
            )

        entry = self._repository.add(
            user_id=user_id,
            request_text=text,
            requested_id=requested_id,
            result=result,
            response_text=reply_text,
        )
        return SearchOutcome(
            result=result,
            requested_id=requested_id,
            reply_text=reply_text,
            history_id=entry.id,
        )

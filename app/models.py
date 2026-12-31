from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Result(str, Enum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    ERROR = "ERROR"


@dataclass(frozen=True)
class Record:
    id: str
    title: str
    category: str
    epoch: str
    hall: str
    description: str

    @classmethod
    def from_dict(cls, data: object) -> "Record":
        if not isinstance(data, dict):
            raise ValueError("record must be a JSON object")

        required = ("id", "title", "category", "epoch", "hall", "description")
        missing = [
            key
            for key in required
            if not isinstance(data.get(key), str) or not data[key].strip()
        ]
        if missing:
            raise ValueError(f"record is missing fields: {', '.join(missing)}")

        return cls(
            id=data["id"].strip().upper(),
            title=data["title"].strip(),
            category=data["category"].strip(),
            epoch=data["epoch"].strip(),
            hall=data["hall"].strip(),
            description=data["description"].strip(),
        )


@dataclass(frozen=True)
class HistoryEntry:
    id: int
    user_id: int | None
    request_text: str
    requested_id: str
    result: Result
    response_text: str
    created_at: str

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "userId": self.user_id,
            "requestText": self.request_text,
            "requestedId": self.requested_id,
            "result": self.result.value,
            "responseText": self.response_text,
            "createdAt": self.created_at,
        }


@dataclass(frozen=True)
class SearchOutcome:
    result: Result
    requested_id: str
    reply_text: str
    history_id: int

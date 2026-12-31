from __future__ import annotations

import pytest

from app.models import Record
from app.storage.repository import HistoryRepository


@pytest.fixture
def record() -> Record:
    return Record(
        id="EX-001",
        title="Самовар тульский",
        category="Быт",
        epoch="Конец XIX века",
        hall="Зал 2. Городской быт",
        description="Латунный самовар объёмом 5 литров.",
    )


@pytest.fixture
def records_payload(record: Record) -> dict:
    return {
        "museum": "Городской краеведческий музей",
        "records": [
            {
                "id": record.id,
                "title": record.title,
                "category": record.category,
                "epoch": record.epoch,
                "hall": record.hall,
                "description": record.description,
            },
            {
                "id": "EX-002",
                "title": "Прялка расписная",
                "category": "Ремёсла",
                "epoch": "Начало XX века",
                "hall": "Зал 3. Народные промыслы",
                "description": "Деревянная прялка с росписью.",
            },
        ],
    }


@pytest.fixture
def repository(tmp_path) -> HistoryRepository:
    return HistoryRepository(str(tmp_path / "history.db"))

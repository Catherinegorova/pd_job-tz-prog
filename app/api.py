from __future__ import annotations

from fastapi import FastAPI, HTTPException

from app.storage.repository import HistoryRepository


def create_app(repository: HistoryRepository) -> FastAPI:
    app = FastAPI(title="Museum Guide API", version="1.0.0")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/history")
    def history() -> list[dict]:
        return [entry.to_dict() for entry in repository.list_all()]

    @app.get("/requests/{request_id}")
    def get_request(request_id: int) -> dict:
        entry = repository.get(request_id)
        if entry is None:
            raise HTTPException(status_code=404, detail="Request not found")
        return entry.to_dict()

    return app

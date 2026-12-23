from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.scemas import PredictionResponse


class HistoryAnimal(BaseModel):
    animal_type: Literal['cat', 'dog']
    primary_color: str
    secondary_color: str | None
    age_group: str
    intake_condition: str
    intake_type: str
    intake_subtype: str | None
    reason_for_intake: str | None
    jurisdiction: str
    intake_month: int


class HistoryItem(PredictionResponse):
    id: int
    created_at: datetime
    animal: HistoryAnimal
    duration_ms: float


class HistoryResponse(BaseModel):
    total: int
    items: list[HistoryItem]


class StatsResponse(BaseModel):
    total: int
    positive: int
    mean_ms: float | None
    p50_ms: float | None
    p95_ms: float | None
    p99_ms: float | None


class DeleteResponse(BaseModel):
    deleted: int

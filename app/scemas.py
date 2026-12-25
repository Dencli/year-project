from typing import Literal

from pydantic import BaseModel, Field


class AnimalInput(BaseModel):
    animal_type: Literal['cat', 'dog']
    primary_color: str
    secondary_color: str | None = None
    sex: str
    intake_condition: str
    intake_type: str
    intake_subtype: str | None = None
    reason_for_intake: str | None = None
    jurisdiction: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    age_group: Literal[
        'до 6 мес', '6-12 мес', '1-3 года', '3-7 лет', '7+ лет', 'неизвестно'
    ]
    intake_month: int = Field(ge=1, le=12)
    intake_year: int


class PredictionResponse(BaseModel):
    prediction: Literal[0, 1]
    probability: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)
    model_version: str


class InfoResponse(BaseModel):
    name: str
    description: str
    model: str
    model_version: str


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool

from statistics import mean, quantiles
from time import perf_counter
from typing import Literal

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.history_schemas import (
    HistoryAnimal,
    HistoryItem,
    HistoryResponse,
    StatsResponse,
)
from app.models import Prediction
from app.scemas import AnimalInput, PredictionResponse


def save_prediction(
    db: Session, animal: AnimalInput, result: PredictionResponse, started: float
) -> None:
    # сохраняем только нужные поля карточки, без точных координат и sex
    animal_history = HistoryAnimal.model_validate(animal, from_attributes=True)

    record = Prediction(
        animal_type=animal.animal_type,
        animal=animal_history.model_dump(mode='json'),
        prediction=result.prediction,
        probability=result.probability,
        threshold=result.threshold,
        model_version=result.model_version,
        duration_ms=0.0,
    )
    db.add(record)
    db.flush()
    # время обработки запроса в миллисекундах
    record.duration_ms = (perf_counter() - started) * 1000
    db.commit()


def get_history(
    db: Session,
    animal_type: str | None,
    prediction: int | None,
    limit: int,
    offset: int,
) -> HistoryResponse:
    query = select(Prediction)
    if animal_type is not None:
        query = query.where(Prediction.animal_type == animal_type)
    if prediction is not None:
        query = query.where(Prediction.prediction == prediction)

    count_query = select(func.count()).select_from(query.subquery())
    total = db.scalar(count_query) or 0

    query = query.order_by(Prediction.id.desc()).offset(offset).limit(limit)
    records = db.scalars(query)

    items = []
    for record in records:
        prediction_value: Literal[0, 1] = 0
        if record.prediction == 1:
            prediction_value = 1

        item = HistoryItem(
            id=record.id,
            created_at=record.created_at,
            animal=HistoryAnimal.model_validate(record.animal),
            prediction=prediction_value,
            probability=record.probability,
            threshold=record.threshold,
            model_version=record.model_version,
            duration_ms=record.duration_ms,
        )
        items.append(item)

    return HistoryResponse(total=total, items=items)


def get_stats(db: Session) -> StatsResponse:
    query = select(Prediction.prediction, Prediction.duration_ms)
    records = list(db.execute(query))
    durations = [record.duration_ms for record in records]
    if not durations:
        return StatsResponse(
            total=0, positive=0, mean_ms=None, p50_ms=None, p95_ms=None, p99_ms=None
        )

    # если запрос был один, все три квантиля будут одинаковыми
    if len(durations) == 1:
        p50 = p95 = p99 = durations[0]
    else:
        percentiles = quantiles(durations, n=100, method='inclusive')
        p50 = percentiles[49]
        p95 = percentiles[94]
        p99 = percentiles[98]

    return StatsResponse(
        total=len(records),
        positive=sum(record.prediction for record in records),
        mean_ms=mean(durations),
        p50_ms=p50,
        p95_ms=p95,
        p99_ms=p99,
    )


def clear_history(db: Session) -> int:
    deleted_ids = db.scalars(delete(Prediction).returning(Prediction.id)).all()
    db.commit()
    return len(deleted_ids)

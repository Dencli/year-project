from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import require_user
from app.db import get_db
from app.history import clear_history, get_history, get_stats
from app.history_schemas import DeleteResponse, HistoryResponse, StatsResponse

router = APIRouter(tags=['history'])
Database = Annotated[Session, Depends(get_db)]


@router.get(
    '/history',
    response_model=HistoryResponse,
    description='история предсказаний с фильтрами и пагинацией.',
)
def history(
    db: Database,
    animal_type: Literal['cat', 'dog'] | None = None,
    prediction: int | None = Query(default=None, ge=0, le=1),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> HistoryResponse:
    return get_history(db, animal_type, prediction, limit, offset)


@router.get(
    '/stats',
    response_model=StatsResponse,
    description='Статистика сохраненных предсказаний. Время обработки /forward в мс до commit.',
)
def stats(db: Database) -> StatsResponse:
    return get_stats(db)


@router.delete(
    '/history',
    response_model=DeleteResponse,
    description='удаляет всю историю предсказаний. требуется JWT.',
    dependencies=[Depends(require_user)],
    responses={
        401: {'description': 'нужен действующий токен'},
        503: {'description': 'не заданы настройки JWT'},
    },
)
def delete_history(db: Database) -> DeleteResponse:
    return DeleteResponse(deleted=clear_history(db))

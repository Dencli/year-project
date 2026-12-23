from time import perf_counter
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import router as auth_router
from app.db import get_db
from app.history import save_prediction
from app.ml.predictor import loaded_data, predict
from app.models import Prediction
from app.routers.history import router as history_router
from app.scemas import AnimalInput, HealthResponse, InfoResponse, PredictionResponse

app = FastAPI()
app.include_router(auth_router)
app.include_router(history_router)


@app.get('/info', response_model=InfoResponse)
def info() -> InfoResponse:
    return InfoResponse(
        name='Home_finder',
        model_version=loaded_data['version'],
        description='Предсказываем, найдет ли питомец дом за 30 дней',
        model='Logistic_Regression',
    )


@app.get(
    '/health',
    response_model=HealthResponse,
    responses={503: {'description': 'модель или база данных недоступны'}},
)
def health(db: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    if loaded_data.get('model') is None:
        raise HTTPException(status_code=503, detail='Not loaded model')
    try:
        db.execute(select(Prediction.id).limit(1))
    except SQLAlchemyError as error:
        raise HTTPException(status_code=503, detail='Database unavailable') from error
    return HealthResponse(status='OK', model_loaded=True)


@app.post('/forward', response_model=PredictionResponse)
def forward(
    data: AnimalInput, db: Annotated[Session, Depends(get_db)]
) -> PredictionResponse:
    started = perf_counter()
    result = PredictionResponse.model_validate(predict(data.model_dump()))
    save_prediction(db, data, result, started)
    return result

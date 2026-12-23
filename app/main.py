from fastapi import FastAPI, HTTPException
from app.ml.predictor import loaded_data
from app.scemas import AnimalInput, PredictionResponse, InfoResponse, HealthResponse
from app.ml.predictor import predict


app = FastAPI()

@app.get("/info", response_model=InfoResponse)
def info():
    results_in_main = {"name": "Home_finder",
                        "model_version": loaded_data['version'],
                        "description": "Предсказываем, найдет ли питомец дом за 30 дней",
                        "model": "Logistic_Regression"}
    return results_in_main

@app.get("/health", response_model=HealthResponse)
def health():
    if loaded_data.get("model") is  None:
        raise HTTPException(
            status_code=503,
            detail="Not loaded model"
        )
    results = {"status": "OK",
                "model_loaded": True}
        
    return results

@app.post("/forward", response_model=PredictionResponse)
def forward(data: AnimalInput):
    
    result_of_prediction = predict(data.model_dump())
    return result_of_prediction

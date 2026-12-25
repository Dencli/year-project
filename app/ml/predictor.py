import pickle
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

from app.scemas import AnimalInput, PredictionResponse

# путь к корню проекта
BASE_DIR = Path(__file__).resolve().parent.parent.parent
MODEL_PATH = BASE_DIR / 'artifacts' / 'my_model.pickle'

with open(MODEL_PATH, 'rb') as file:
    loaded_data = pickle.load(file)


def predict(data: AnimalInput) -> PredictionResponse:
    df = pd.DataFrame([data.model_dump()], columns=loaded_data['features'])
    df = df.replace({None: np.nan})
    model = loaded_data['model']
    threshold = float(loaded_data['threshold'])
    probability = float(model.predict_proba(df)[0, 1])
    prediction: Literal[0, 1] = 0 if probability < threshold else 1
    return PredictionResponse(
        prediction=prediction,
        probability=probability,
        threshold=threshold,
        model_version=loaded_data['version'],
    )

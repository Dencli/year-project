import pandas as pd
from pathlib import Path
import pickle
import numpy as np


BASE_DIR = Path(__file__).resolve().parent.parent.parent # путь к корню проекта
MODEL_PATH = BASE_DIR/"artifacts"/"my_model.pickle"

with open(MODEL_PATH, "rb") as file:
    loaded_data = pickle.load(file)


model = loaded_data['model']
threshold = loaded_data['threshold']
features = loaded_data['features']


def predict(data):
    df = pd.DataFrame([data], columns=features)
    df =df.replace({None: np.nan})
    probability = model.predict_proba(df)[0, 1]
    prediction = 0 if probability < threshold else 1
    
    result = {"prediction": prediction, 
              "probability": float(probability), 
              "threshold": float(threshold),
              "model_version": loaded_data['version']}
    return result

"""Predicción de compatibilidad usando el modelo entrenado (model.pkl)."""

import os

import joblib

from matchmaking.ml.features import features_a_vector

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'model.pkl')

_modelo = None


def _cargar_modelo():
    global _modelo
    if _modelo is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(
                'El modelo no está entrenado. Ejecuta `python manage.py train`.'
            )
        _modelo = joblib.load(MODEL_PATH)
    return _modelo


def predecir_match(features: dict) -> dict:
    """Devuelve la probabilidad de match y la decisión (0/1) para un par.

    Recibe el diccionario de features producido por construir_features().
    """
    modelo = _cargar_modelo()
    vector = [features_a_vector(features)]
    probabilidad = float(modelo.predict_proba(vector)[0][1])
    return {
        'probabilidad': round(probabilidad, 4),
        'match': int(probabilidad >= 0.5),
    }

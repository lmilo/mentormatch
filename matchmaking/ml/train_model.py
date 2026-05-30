"""Entrenamiento del modelo de compatibilidad con regresión logística."""

import os

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

from matchmaking.models import MatchTraining
from matchmaking.ml.features import FEATURE_NAMES

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'model.pkl')


def entrenar_modelo():
    datos = list(MatchTraining.objects.all().values())
    if not datos:
        raise ValueError(
            'No hay datos de entrenamiento. Ejecuta primero generar_dataset().'
        )

    df = pd.DataFrame(datos)
    X = df[FEATURE_NAMES]
    y = df['match']

    if y.nunique() < 2:
        raise ValueError(
            'El dataset tiene una sola clase de match. Registra personas más '
            'variadas para obtener ejemplos positivos y negativos.'
        )

    # fit(): la IA aprende los pesos b_i de la regresión logística
    #   P(y=1) = 1 / (1 + e^-(b0 + b1*x1 + ... + bn*xn))
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y,
    )
    modelo = LogisticRegression(max_iter=1000)
    modelo.fit(X_train, y_train)

    accuracy = accuracy_score(y_test, modelo.predict(X_test))

    joblib.dump(modelo, MODEL_PATH)
    print(f'Modelo entrenado y guardado en {MODEL_PATH}')
    print(f'Accuracy en test: {accuracy:.3f}')
    return accuracy

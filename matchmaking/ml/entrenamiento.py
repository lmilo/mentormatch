"""Entrenamiento y evaluacion del modelo de compatibilidad.

Decisiones de evaluacion:
- Split por aprendiz (`GroupShuffleSplit`): un aprendiz nunca aparece en train
  y en test a la vez. Con split por fila el modelo "reconoceria" al aprendiz.
- Se comparan dos baselines sobre el mismo test: la regla ingenua (solo
  cobertura de habilidades) y un orden aleatorio.
- Metricas: ROC-AUC y PR-AUC (ranking), Brier (calibracion) y precision@3 (la
  metrica del producto: acertar en el top-3 que ve el coordinador).
- Las metricas salen de un modelo entrenado sobre el split; el artefacto
  guardado se reajusta con todos los datos y la misma configuracion.
"""

from __future__ import annotations

import io

import joblib
import numpy as np
from django.db import transaction
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from matchmaking.ml.features import FEATURE_NAMES, a_matriz
from matchmaking.models import ModelVersion, Valoracion

MIN_MUESTRAS = 40
SEMILLA_POR_DEFECTO = 42


class DatosInsuficientes(ValueError):
    pass


def _nuevo_pipeline(semilla: int) -> Pipeline:
    return Pipeline([
        ('escala', StandardScaler()),
        ('logit', LogisticRegression(max_iter=1000, random_state=semilla)),
    ])


def _precision_en_k(y, puntajes, grupos, k: int = 3) -> float:
    """Promedio, por aprendiz, de la fraccion de exitos en sus k mejor puntuados.
    Solo cuenta aprendices con al menos k valoraciones en test."""
    valores = []
    for g in np.unique(grupos):
        idx = np.where(grupos == g)[0]
        if len(idx) < k:
            continue
        mejores = idx[np.argsort(-puntajes[idx], kind='stable')[:k]]
        valores.append(y[mejores].mean())
    return float(np.mean(valores)) if valores else float('nan')


def _metricas(y, puntajes, grupos) -> dict:
    return {
        'roc_auc': round(float(roc_auc_score(y, puntajes)), 4),
        'pr_auc': round(float(average_precision_score(y, puntajes)), 4),
        'precision_at_3': round(_precision_en_k(y, puntajes, grupos), 4),
    }


def cargar_datos():
    filas = list(Valoracion.objects.all().values_list('features', 'puntaje', 'aprendiz_id'))
    X = a_matriz([f for f, _, _ in filas])
    y = np.array([int(p >= 4) for _, p, _ in filas])
    grupos = np.array([a for _, _, a in filas])
    return X, y, grupos


def evaluar(X, y, grupos, semilla: int) -> dict:
    """Modelo frente a baselines sobre un split por aprendiz."""
    division = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=semilla)
    entrena, prueba = next(division.split(X, y, grupos))
    if len(set(y[entrena])) < 2 or len(set(y[prueba])) < 2:
        raise DatosInsuficientes('El split quedo con una sola clase; faltan valoraciones variadas.')

    modelo = _nuevo_pipeline(semilla).fit(X[entrena], y[entrena])
    prob = modelo.predict_proba(X[prueba])[:, 1]
    y_t, g_t = y[prueba], grupos[prueba]

    rng = np.random.default_rng(semilla)
    cobertura = X[prueba][:, FEATURE_NAMES.index('cobertura')]

    return {
        'modelo': {**_metricas(y_t, prob, g_t), 'brier': round(float(brier_score_loss(y_t, prob)), 4)},
        'baseline_cobertura': _metricas(y_t, cobertura, g_t),
        'baseline_aleatorio': _metricas(y_t, rng.random(len(y_t)), g_t),
        'n_train': int(len(entrena)),
        'n_test': int(len(prueba)),
        'tasa_exito_test': round(float(y_t.mean()), 4),
    }


@transaction.atomic
def entrenar(semilla: int = SEMILLA_POR_DEFECTO) -> ModelVersion:
    """Entrena con todas las valoraciones, guarda una nueva version y la activa."""
    X, y, grupos = cargar_datos()
    if len(y) < MIN_MUESTRAS:
        raise DatosInsuficientes(
            f'Hay {len(y)} valoraciones; se necesitan al menos {MIN_MUESTRAS}.',
        )
    if len(set(y)) < 2:
        raise DatosInsuficientes('Todas las valoraciones tienen el mismo resultado.')

    metricas = evaluar(X, y, grupos, semilla)

    final = _nuevo_pipeline(semilla).fit(X, y)
    buffer = io.BytesIO()
    joblib.dump(final, buffer)

    coef = final.named_steps['logit'].coef_[0]
    ModelVersion.objects.filter(activo=True).update(activo=False)
    return ModelVersion.objects.create(
        artefacto=buffer.getvalue(),
        metricas=metricas,
        coeficientes={n: round(float(c), 4) for n, c in zip(FEATURE_NAMES, coef, strict=False)},
        n_muestras=int(len(y)),
        semilla=semilla,
        activo=True,
    )

"""Prediccion y explicacion con la version activa del modelo."""

from __future__ import annotations

import io

import joblib
import numpy as np
from django.db.models import Count

from matchmaking.ml.entrenamiento import DatosInsuficientes, entrenar
from matchmaking.ml.features import FEATURE_LABELS, FEATURE_NAMES, a_matriz, construir_features
from matchmaking.models import Aprendiz, Mentor, ModelVersion

# Cache en proceso: (id de la version, pipeline). Se invalida al cambiar de version.
_cache: dict = {'id': None, 'pipeline': None}


class SinModelo(RuntimeError):
    pass


def version_activa() -> ModelVersion | None:
    return ModelVersion.objects.filter(activo=True).first()


def _pipeline():
    version = ModelVersion.objects.filter(activo=True).only('id').first()
    if version is None:
        # Sin version activa se entrena con la semilla fija en el primer uso.
        try:
            version = entrenar()
        except DatosInsuficientes as exc:
            raise SinModelo(str(exc)) from exc
    if _cache['id'] != version.id:
        completa = ModelVersion.objects.get(pk=version.id)
        _cache['pipeline'] = joblib.load(io.BytesIO(bytes(completa.artefacto)))
        _cache['id'] = version.id
    return _cache['pipeline']


def mentores_con_carga():
    return Mentor.objects.prefetch_related('habilidades').annotate(carga_actual=Count('asignaciones'))


def puntuar(aprendiz: Aprendiz, mentores: list[Mentor]) -> list[dict]:
    """Probabilidad y explicacion de cada mentor para un aprendiz."""
    if not mentores:
        return []
    pipeline = _pipeline()
    features = [construir_features(aprendiz, m) for m in mentores]
    X = a_matriz(features)
    probabilidades = pipeline.predict_proba(X)[:, 1]

    # Contribucion al logit de cada feature respecto al par promedio:
    # coef_i * z_i. Es exacta porque la regresion logistica es lineal en el logit.
    escala, logit = pipeline.named_steps['escala'], pipeline.named_steps['logit']
    contribuciones = logit.coef_[0] * escala.transform(X)

    resultados = []
    for mentor, f, prob, contrib in zip(mentores, features, probabilidades, contribuciones, strict=False):
        resultados.append({
            'mentor': mentor,
            'probabilidad': round(float(prob), 4),
            'features': f,
            'explicacion': [
                {'feature': n, 'etiqueta': FEATURE_LABELS[n], 'valor': round(f[n], 3),
                 'contribucion': round(float(c), 3)}
                for n, c in sorted(zip(FEATURE_NAMES, contrib, strict=False), key=lambda t: -abs(t[1]))
            ],
        })
    return resultados


def mejores_matches(aprendiz: Aprendiz, k: int = 3, solo_con_cupo: bool = True) -> list[dict]:
    mentores = list(mentores_con_carga())
    if solo_con_cupo:
        mentores = [m for m in mentores if m.carga_actual < m.cupo]
    ranking = puntuar(aprendiz, mentores)
    ranking.sort(key=lambda r: r['probabilidad'], reverse=True)
    return ranking[:k]


def matriz_probabilidades(aprendices: list[Aprendiz], mentores: list[Mentor]) -> np.ndarray:
    """Probabilidades (aprendices x mentores) de una sola pasada por el modelo."""
    pipeline = _pipeline()
    X = a_matriz([construir_features(a, m) for a in aprendices for m in mentores])
    return pipeline.predict_proba(X)[:, 1].reshape(len(aprendices), len(mentores))

"""Features de afinidad entre un aprendiz y un mentor.

Fuente unica de verdad: el simulador, el entrenamiento, el predictor y las
vistas pasan por aqui, asi el vector de entrada es identico al entrenar y al
predecir (evita el training/serving skew).

La relacion es asimetrica: el aprendiz *busca* habilidades y el mentor las
*ofrece*, por eso la señal principal es la cobertura (cuanto de lo que busca
queda cubierto) y no un Jaccard simetrico. El Jaccard sigue como feature
secundaria porque penaliza a mentores con perfiles muy dispersos.
"""

from __future__ import annotations

import numpy as np

from matchmaking.models import Aprendiz, Mentor

FEATURE_NAMES = [
    'cobertura',
    'jaccard_skills',
    'horario',
    'idioma',
    'estilo',
    'exp_ok',
    'carga',
]

# Nombre legible de cada feature, usado en la explicacion de la UI y la API.
FEATURE_LABELS = {
    'cobertura': 'Habilidades que busca y el mentor ofrece',
    'jaccard_skills': 'Perfiles de habilidades parecidos',
    'horario': 'Horarios en común',
    'idioma': 'Idioma en común',
    'estilo': 'Estilo de mentoría',
    'exp_ok': 'Brecha de experiencia adecuada',
    'carga': 'Cupo libre del mentor',
}

# Brecha de experiencia (anios del mentor menos anios del aprendiz) en la que
# la mentoria funciona: ni tan cerca que no haya que ensenar, ni tan lejos que
# el mentor ya no recuerde los problemas del nivel.
BRECHA_MIN, BRECHA_MAX = 2, 12


def jaccard(a: set, b: set) -> float:
    """|A∩B| / |A∪B|. Devuelve 0.0 si ambos conjuntos estan vacios."""
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def _solape(a: set, b: set) -> float:
    """Fraccion de la menor disponibilidad que coincide (0.0 si alguna es vacia)."""
    menor = min(len(a), len(b))
    return len(a & b) / menor if menor else 0.0


def carga_mentor(mentor: Mentor) -> float:
    """Asignaciones actuales sobre cupo. Usa la anotacion `carga_actual` si
    el queryset la trae; si no, consulta la base."""
    actual = getattr(mentor, 'carga_actual', None)
    if actual is None:
        actual = mentor.asignaciones.count()
    return min(actual / mentor.cupo, 1.0)


def construir_features(aprendiz: Aprendiz, mentor: Mentor) -> dict[str, float]:
    # `.all()` respeta el prefetch_related; `.filter()` lo ignoraria (N+1).
    busca = {s.pk for s in aprendiz.habilidades_buscadas.all()}
    ofrece = {s.pk for s in mentor.habilidades.all()}
    brecha = mentor.anios_experiencia - aprendiz.anios_experiencia

    return {
        'cobertura': len(busca & ofrece) / len(busca) if busca else 0.0,
        'jaccard_skills': jaccard(busca, ofrece),
        'horario': _solape(set(aprendiz.horarios), set(mentor.horarios)),
        'idioma': float(bool(set(aprendiz.idiomas) & set(mentor.idiomas))),
        'estilo': jaccard(set(aprendiz.estilos), set(mentor.estilos)),
        'exp_ok': float(BRECHA_MIN <= brecha <= BRECHA_MAX),
        'carga': carga_mentor(mentor),
    }


def a_vector(features: dict[str, float]) -> list[float]:
    return [features[nombre] for nombre in FEATURE_NAMES]


def a_matriz(lista: list[dict[str, float]]) -> np.ndarray:
    return np.array([a_vector(f) for f in lista], dtype=float)

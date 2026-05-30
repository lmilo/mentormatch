"""Generación del dataset de entrenamiento a partir de las personas registradas.

Recorre todos los pares de personas, calcula sus features de afinidad y les
asigna una etiqueta de match con una regla heurística basada en la similitud
acumulada y la cercanía de edad.
"""

from matchmaking.models import Person, MatchTraining
from matchmaking.ml.features import CATEGORIAS, construir_features

# Umbrales de la regla de etiquetado (heurística inicial supervisada).
UMBRAL_SIMILITUD = 2.0   # suma de similitudes de Jaccard (máx = nº de categorías)
UMBRAL_EDAD = 8          # diferencia de edad máxima para considerar match


def _etiquetar(features: dict) -> int:
    score = sum(features[f'sim_{cat.value}'] for cat in CATEGORIAS)
    return int(score >= UMBRAL_SIMILITUD and features['edad_diff'] <= UMBRAL_EDAD)


def generar_dataset():
    personas = list(Person.objects.prefetch_related('preferencias').all())

    MatchTraining.objects.all().delete()

    registros = []
    for i in range(len(personas)):
        for j in range(i + 1, len(personas)):
            features = construir_features(personas[i], personas[j])
            registros.append(
                MatchTraining(match=_etiquetar(features), **features)
            )

    MatchTraining.objects.bulk_create(registros)
    print(f'Dataset generado: {len(registros)} registros '
          f'({sum(r.match for r in registros)} matches).')
    return len(registros)

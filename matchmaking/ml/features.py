"""Extracción de features para el modelo de compatibilidad.

Fuente única de verdad: la usan el generador de dataset, el entrenamiento,
el predictor y las vistas. Así el vector de entrada del modelo es idéntico en
entrenamiento y en predicción (evita el clásico training/serving skew).
"""

from matchmaking.models import Preference

# Categorías sobre las que se calcula afinidad entre dos personas.
CATEGORIAS = [
    Preference.Category.MUSICA,
    Preference.Category.DEPORTE,
    Preference.Category.HOBBY,
    Preference.Category.MASCOTA,
    Preference.Category.INTERES,
    Preference.Category.PERSONALIDAD,
]

# Orden canónico de las columnas/features que recibe el modelo.
FEATURE_NAMES = ['edad_diff'] + [f'sim_{cat.value}' for cat in CATEGORIAS]


def jaccard(a: set, b: set) -> float:
    """Similitud de Jaccard entre dos conjuntos: |A∩B| / |A∪B|.

    Devuelve 0.0 si ambos están vacíos (no hay información para comparar).
    """
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def construir_features(p1, p2) -> dict:
    """Construye el diccionario de features para un par de personas.

    Reemplaza las igualdades binarias del ejercicio base por similitudes de
    Jaccard continuas en [0, 1], aprovechando que cada persona puede tener
    varias preferencias por categoría.
    """
    features = {'edad_diff': abs(p1.edad - p2.edad)}
    for cat in CATEGORIAS:
        features[f'sim_{cat.value}'] = jaccard(
            p1.preferencias_por_categoria(cat),
            p2.preferencias_por_categoria(cat),
        )
    return features


def features_a_vector(features: dict) -> list:
    """Convierte el diccionario de features al vector ordenado del modelo."""
    return [features[name] for name in FEATURE_NAMES]

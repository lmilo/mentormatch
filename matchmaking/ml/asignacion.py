"""Asignacion optima de aprendices a mentores respetando cupos.

Cada mentor se replica tantas veces como cupo libre tenga y se resuelve un
problema de asignacion lineal (algoritmo hungaro, `scipy`) que maximiza la
suma de probabilidades. Un top-1 voraz por aprendiz satura a los mentores
mas populares; el optimo global reparte mejor.
"""

from __future__ import annotations

import numpy as np
from django.db import transaction
from scipy.optimize import linear_sum_assignment

from matchmaking.ml.predictor import matriz_probabilidades, mentores_con_carga
from matchmaking.models import Aprendiz, Asignacion

UMBRAL_POR_DEFECTO = 0.5


@transaction.atomic
def asignar_pendientes(umbral: float = UMBRAL_POR_DEFECTO) -> dict:
    """Asigna a los aprendices sin mentor. No toca las asignaciones previas."""
    aprendices = list(
        Aprendiz.objects.filter(asignacion__isnull=True).prefetch_related('habilidades_buscadas'),
    )
    mentores = [m for m in mentores_con_carga() if m.carga_actual < m.cupo]
    if not aprendices or not mentores:
        return {'asignados': 0, 'sin_asignar': len(aprendices), 'suma_probabilidad': 0.0}

    probs = matriz_probabilidades(aprendices, mentores)

    # Columnas = una por cada plaza libre de cada mentor.
    columna_a_mentor = [i for i, m in enumerate(mentores) for _ in range(m.cupo - m.carga_actual)]
    matriz = probs[:, columna_a_mentor]
    filas, columnas = linear_sum_assignment(-matriz)

    creadas = []
    for fila, columna in zip(filas, columnas, strict=False):
        prob = float(matriz[fila, columna])
        if prob >= umbral:
            creadas.append(Asignacion(
                aprendiz=aprendices[fila],
                mentor=mentores[columna_a_mentor[columna]],
                probabilidad=round(prob, 4),
            ))
    Asignacion.objects.bulk_create(creadas)

    return {
        'asignados': len(creadas),
        'sin_asignar': len(aprendices) - len(creadas),
        'suma_probabilidad': round(float(np.sum([a.probabilidad for a in creadas])), 4),
    }


@transaction.atomic
def reiniciar_y_asignar(umbral: float = UMBRAL_POR_DEFECTO) -> dict:
    Asignacion.objects.all().delete()
    return asignar_pendientes(umbral)

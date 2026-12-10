"""Mundo sintetico: catalogo, personas ficticias y valoraciones de sesiones.

No hay datos reales. Las valoraciones salen de pesos *ocultos* que el modelo
nunca ve: el modelo debe recuperarlos a partir de las features. Es el
reemplazo honesto del etiquetado circular del ejercicio original, donde la
etiqueta era una regla calculada con las mismas features que se le daban al
modelo (asi cualquier accuracy era trivial).

La regla ingenua que sirve de baseline (cobertura de habilidades) solo conoce
una parte de la señal; el modelo debe superarla por margen.
"""

from __future__ import annotations

import numpy as np
from django.db import transaction

from matchmaking.ml.features import construir_features
from matchmaking.models import (
    ESTILOS,
    HORARIOS,
    IDIOMAS,
    Aprendiz,
    Asignacion,
    Mentor,
    Skill,
    Valoracion,
)

CATALOGO = {
    Skill.Area.BACKEND: ['Python', 'Django', 'Node.js', 'Java', 'SQL', 'APIs REST'],
    Skill.Area.FRONTEND: ['JavaScript', 'React', 'Vue', 'CSS', 'Accesibilidad', 'TypeScript'],
    Skill.Area.DATOS: ['Pandas', 'Machine Learning', 'Estadística', 'Visualización',
                       'SQL analítico', 'MLOps'],
    Skill.Area.DEVOPS: ['Docker', 'CI/CD', 'Linux', 'AWS', 'Kubernetes', 'Monitoreo'],
    Skill.Area.CARRERA: ['Entrevistas técnicas', 'Portafolio', 'Liderazgo',
                         'Comunicación', 'Freelance', 'Inglés técnico'],
}

NOMBRES = ['Ana', 'Bruno', 'Carla', 'Diego', 'Elena', 'Felipe', 'Gabriela', 'Hugo',
           'Ines', 'Julian', 'Karen', 'Leo', 'Marta', 'Nicolas', 'Olivia', 'Pablo',
           'Quique', 'Rosa', 'Sergio', 'Tatiana', 'Ulises', 'Valentina', 'Wilson', 'Ximena']
APELLIDOS = ['Rojas', 'Mendez', 'Castro', 'Vargas', 'Ortiz', 'Pardo', 'Salas', 'Navarro',
             'Cruz', 'Lara', 'Duque', 'Ibarra', 'Meza', 'Ponce', 'Rueda', 'Soto',
             'Tello', 'Uribe', 'Varela', 'Zuleta']

# Pesos ocultos de la "verdad" simulada (logit de una sesion exitosa).
PESOS_REALES = {
    'cobertura': 2.4,
    'jaccard_skills': 0.0,
    'horario': 1.8,
    'idioma': 1.4,
    'estilo': 1.1,
    'exp_ok': 1.0,
    'carga': -1.6,
}
SESGO_REAL = -2.9
RUIDO = 0.5


def sembrar_catalogo() -> list[Skill]:
    skills = []
    for area, nombres in CATALOGO.items():
        for nombre in nombres:
            skill, _ = Skill.objects.get_or_create(area=area, nombre=nombre)
            skills.append(skill)
    return skills


def _subconjunto(rng, opciones: list, minimo: int, maximo: int) -> list:
    k = int(rng.integers(minimo, maximo + 1))
    idx = rng.choice(len(opciones), size=min(k, len(opciones)), replace=False)
    return [opciones[i] for i in sorted(idx)]


def _skills_enfocadas(rng, skills: list[Skill], minimo: int, maximo: int) -> list[Skill]:
    """Mezcla un area principal con alguna habilidad suelta, como un perfil real."""
    areas = sorted({s.area for s in skills})
    principal = areas[int(rng.integers(len(areas)))]
    del_area = [s for s in skills if s.area == principal]
    resto = [s for s in skills if s.area != principal]
    n = int(rng.integers(minimo, maximo + 1))
    n_area = min(len(del_area), max(1, n - 1))
    elegidas = _subconjunto(rng, del_area, n_area, n_area)
    elegidas += _subconjunto(rng, resto, n - n_area, n - n_area) if n > n_area else []
    return elegidas


def _nombre_unico(rng, usados: set[str]) -> str:
    while True:
        nombre = f'{NOMBRES[int(rng.integers(len(NOMBRES)))]} ' \
                 f'{APELLIDOS[int(rng.integers(len(APELLIDOS)))]}'
        if nombre not in usados:
            usados.add(nombre)
            return nombre


def _disponibilidad(rng) -> dict:
    return {
        'horarios': _subconjunto(rng, HORARIOS, 3, 8),
        'idiomas': _subconjunto(rng, IDIOMAS, 1, 2) if rng.random() < 0.5 else ['es'],
        'estilos': _subconjunto(rng, ESTILOS, 1, 2),
    }


def _probabilidad_exito(features: dict, rng) -> float:
    logit = SESGO_REAL + sum(PESOS_REALES[k] * features[k] for k in PESOS_REALES)
    logit += rng.normal(0, RUIDO)
    return 1 / (1 + np.exp(-logit))


@transaction.atomic
def generar_mundo(
    semilla: int = 7,
    n_mentores: int = 36,
    n_aprendices: int = 100,
    valoraciones_por_aprendiz: int = 8,
) -> dict:
    """Crea mentores, aprendices y valoraciones. Reemplaza lo que haya."""
    rng = np.random.default_rng(semilla)

    Valoracion.objects.all().delete()
    Asignacion.objects.all().delete()
    Mentor.objects.all().delete()
    Aprendiz.objects.all().delete()
    Skill.objects.all().delete()
    skills = sembrar_catalogo()

    usados: set[str] = set()
    mentores = []
    for _ in range(n_mentores):
        mentor = Mentor.objects.create(
            nombre=_nombre_unico(rng, usados),
            anios_experiencia=int(rng.integers(4, 21)),
            cupo=int(rng.integers(2, 5)),
            **_disponibilidad(rng),
        )
        mentor.habilidades.set(_skills_enfocadas(rng, skills, 3, 6))
        mentores.append(mentor)

    aprendices = []
    for _ in range(n_aprendices):
        aprendiz = Aprendiz.objects.create(
            nombre=_nombre_unico(rng, usados),
            anios_experiencia=int(rng.integers(0, 6)),
            **_disponibilidad(rng),
        )
        buscadas = _skills_enfocadas(rng, skills, 2, 4)
        aprendiz.habilidades_buscadas.set(buscadas)
        aprendiz.objetivo = f'Mejorar en {buscadas[0].nombre}'
        aprendiz.save(update_fields=['objetivo'])
        aprendices.append(aprendiz)

    # Se recargan con prefetch para no hacer una consulta por feature.
    mentores = list(Mentor.objects.prefetch_related('habilidades'))
    aprendices = list(Aprendiz.objects.prefetch_related('habilidades_buscadas'))

    filas = []
    for aprendiz in aprendices:
        busca = {s.pk for s in aprendiz.habilidades_buscadas.all()}
        afines = [m for m in mentores if busca & {s.pk for s in m.habilidades.all()}]
        # Mitad con algun solape y mitad al azar: sin esto casi todo seria cobertura 0.
        n_afines = min(len(afines), valoraciones_por_aprendiz // 2)
        elegidos = [afines[i] for i in rng.choice(len(afines), n_afines, replace=False)] \
            if n_afines else []
        resto = [m for m in mentores if m not in elegidos]
        faltan = valoraciones_por_aprendiz - len(elegidos)
        elegidos += [resto[i] for i in rng.choice(len(resto), faltan, replace=False)]

        for mentor in elegidos:
            mentor.carga_actual = int(rng.integers(0, mentor.cupo + 1))
            features = construir_features(aprendiz, mentor)
            exito = rng.random() < _probabilidad_exito(features, rng)
            puntaje = int(rng.integers(4, 6) if exito else rng.integers(1, 4))
            filas.append(Valoracion(
                aprendiz=aprendiz, mentor=mentor, features=features, puntaje=puntaje,
            ))
    Valoracion.objects.bulk_create(filas)

    return {
        'mentores': n_mentores,
        'aprendices': n_aprendices,
        'valoraciones': len(filas),
    }

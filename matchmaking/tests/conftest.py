import pytest

from matchmaking.ml.entrenamiento import entrenar
from matchmaking.ml.simulador import generar_mundo
from matchmaking.models import Aprendiz, Mentor, Skill


@pytest.fixture
def mundo(db):
    """Mundo sintetico chico y rapido; suficiente para API, UI y asignacion."""
    generar_mundo(semilla=3, n_mentores=12, n_aprendices=40, valoraciones_por_aprendiz=8)
    return {'mentores': Mentor.objects.count(), 'aprendices': Aprendiz.objects.count()}


@pytest.fixture
def modelo(mundo):
    return entrenar(semilla=42)


@pytest.fixture
def aprendiz(mundo):
    return Aprendiz.objects.prefetch_related('habilidades_buscadas').first()


@pytest.fixture
def skills(db):
    """Cuatro skills con id conocido para probar features a mano."""
    return {n: Skill.objects.create(area='backend', nombre=n) for n in ['A', 'B', 'C', 'D']}


def crear_mentor(skills_ofrece, **kw):
    from matchmaking.models import Mentor
    datos = {'nombre': 'M', 'anios_experiencia': 8, 'cupo': 2,
             'horarios': ['lun-man'], 'idiomas': ['es'], 'estilos': ['practico']} | kw
    mentor = Mentor.objects.create(**datos)
    mentor.habilidades.set(skills_ofrece)
    return Mentor.objects.prefetch_related('habilidades').get(pk=mentor.pk)


def crear_aprendiz(skills_busca, **kw):
    datos = {'nombre': 'P', 'anios_experiencia': 2,
             'horarios': ['lun-man'], 'idiomas': ['es'], 'estilos': ['practico']} | kw
    aprendiz = Aprendiz.objects.create(**datos)
    aprendiz.habilidades_buscadas.set(skills_busca)
    return Aprendiz.objects.prefetch_related('habilidades_buscadas').get(pk=aprendiz.pk)

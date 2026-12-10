import pytest

from matchmaking.ml.entrenamiento import DatosInsuficientes, entrenar
from matchmaking.ml.simulador import generar_mundo
from matchmaking.models import ModelVersion, Valoracion


@pytest.mark.django_db
class TestEntrenamiento:
    def test_es_reproducible_con_la_misma_semilla(self, mundo):
        v1 = entrenar(semilla=42)
        v2 = entrenar(semilla=42)
        assert v1.coeficientes == v2.coeficientes
        assert v1.metricas == v2.metricas

    def test_solo_una_version_queda_activa(self, mundo):
        entrenar()
        entrenar()
        assert ModelVersion.objects.filter(activo=True).count() == 1
        assert ModelVersion.objects.count() == 2

    def test_falla_con_pocos_datos(self, db):
        with pytest.raises(DatosInsuficientes):
            entrenar()

    def test_falla_si_todas_las_valoraciones_son_iguales(self, mundo):
        Valoracion.objects.update(puntaje=5)
        with pytest.raises(DatosInsuficientes):
            entrenar()

    def test_coeficientes_tienen_el_signo_de_los_pesos_reales(self, mundo):
        # El simulador penaliza la carga y premia la cobertura: el modelo debe recuperarlo.
        c = entrenar().coeficientes
        assert c['cobertura'] > 0
        assert c['carga'] < 0


@pytest.mark.django_db
def test_modelo_supera_a_los_baselines_con_margen():
    """Metrica minima sobre los datos sinteticos por defecto.

    El baseline ingenuo (solo cobertura) conoce una parte de la señal; el
    modelo ve horario, idioma, estilo, experiencia y carga, asi que debe
    ganarle por margen y no apenas por ruido.
    """
    generar_mundo()
    m = entrenar().metricas
    assert m['modelo']['roc_auc'] >= m['baseline_cobertura']['roc_auc'] + 0.05
    assert m['modelo']['precision_at_3'] > m['baseline_cobertura']['precision_at_3']
    assert m['modelo']['roc_auc'] > 0.65
    assert 0.35 <= m['baseline_aleatorio']['roc_auc'] <= 0.65   # el azar queda cerca de 0.5
    assert m['modelo']['brier'] < 0.25                          # mejor que predecir siempre 0.5

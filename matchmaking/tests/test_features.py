import pytest

from matchmaking.ml.features import FEATURE_NAMES, a_vector, construir_features, jaccard

from .conftest import crear_aprendiz, crear_mentor


class TestJaccard:
    def test_conjuntos_identicos_dan_uno(self):
        assert jaccard({1, 2}, {1, 2}) == 1.0

    def test_conjuntos_disjuntos_dan_cero(self):
        assert jaccard({1}, {2}) == 0.0

    def test_ambos_vacios_dan_cero_sin_dividir_por_cero(self):
        assert jaccard(set(), set()) == 0.0

    def test_solape_parcial(self):
        # {Rock, Pop, Jazz} vs {Pop, Jazz, Salsa}: 2 en comun de 4 en total.
        assert jaccard({'Rock', 'Pop', 'Jazz'}, {'Pop', 'Jazz', 'Salsa'}) == 0.5

    def test_es_simetrica(self):
        assert jaccard({1, 2, 3}, {3, 4}) == jaccard({3, 4}, {1, 2, 3})


@pytest.mark.django_db
class TestFeatures:
    def test_cobertura_es_asimetrica(self, skills):
        a = crear_aprendiz([skills['A'], skills['B']])
        m = crear_mentor([skills['A'], skills['B'], skills['C'], skills['D']])
        f = construir_features(a, m)
        assert f['cobertura'] == 1.0          # cubre todo lo que busca
        assert f['jaccard_skills'] == 0.5     # pero su perfil es mas amplio

    def test_cobertura_parcial(self, skills):
        a = crear_aprendiz([skills['A'], skills['B']])
        m = crear_mentor([skills['A']])
        assert construir_features(a, m)['cobertura'] == 0.5

    def test_aprendiz_sin_busquedas_da_cobertura_cero(self, skills):
        a = crear_aprendiz([])
        m = crear_mentor([skills['A']])
        assert construir_features(a, m)['cobertura'] == 0.0

    @pytest.mark.parametrize('anios_mentor,esperado', [(3, 1.0), (13, 1.0), (14, 0.0), (3 - 1, 0.0)])
    def test_brecha_de_experiencia(self, skills, anios_mentor, esperado):
        a = crear_aprendiz([skills['A']], anios_experiencia=1)  # brecha = mentor - 1
        m = crear_mentor([skills['A']], anios_experiencia=anios_mentor)
        assert construir_features(a, m)['exp_ok'] == esperado

    def test_horario_idioma_y_estilo(self, skills):
        a = crear_aprendiz([skills['A']], horarios=['lun-man', 'mar-tar'], idiomas=['es'], estilos=['practico'])
        m = crear_mentor([skills['A']], horarios=['lun-man'], idiomas=['en'], estilos=['practico', 'teorico'])
        f = construir_features(a, m)
        assert f['horario'] == 1.0   # el unico horario del mentor coincide
        assert f['idioma'] == 0.0
        assert f['estilo'] == 0.5

    def test_carga_se_acota_a_uno(self, skills):
        m = crear_mentor([skills['A']], cupo=2)
        m.carga_actual = 5
        a = crear_aprendiz([skills['A']])
        assert construir_features(a, m)['carga'] == 1.0

    def test_vector_respeta_el_orden_canonico(self, skills):
        a = crear_aprendiz([skills['A']])
        m = crear_mentor([skills['A']])
        f = construir_features(a, m)
        assert a_vector(f) == [f[n] for n in FEATURE_NAMES]

    def test_no_consulta_la_base_con_prefetch(self, skills, django_assert_num_queries):
        a = crear_aprendiz([skills['A']])
        m = crear_mentor([skills['A']])
        m.carga_actual = 0
        with django_assert_num_queries(0):
            construir_features(a, m)

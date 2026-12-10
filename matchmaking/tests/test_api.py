import math

import pytest
from rest_framework.test import APIClient

from matchmaking.ml import predictor
from matchmaking.models import Aprendiz, Asignacion, Mentor, Valoracion


@pytest.fixture
def api():
    return APIClient()


@pytest.mark.django_db
class TestMatches:
    def test_devuelve_k_mentores_ordenados_por_probabilidad(self, api, modelo, aprendiz):
        r = api.get(f'/api/aprendices/{aprendiz.pk}/matches/?k=3')
        assert r.status_code == 200
        probs = [m['probabilidad'] for m in r.json()]
        assert len(probs) == 3
        assert probs == sorted(probs, reverse=True)

    def test_la_explicacion_suma_el_logit_exacto(self, api, modelo, aprendiz):
        """contribuciones + intercepto == logit(probabilidad): la explicacion es fiel, no decorativa."""
        top = api.get(f'/api/aprendices/{aprendiz.pk}/matches/?k=1').json()[0]
        intercepto = predictor._pipeline().named_steps['logit'].intercept_[0]
        logit = intercepto + sum(e['contribucion'] for e in top['explicacion'])
        esperado = math.log(top['probabilidad'] / (1 - top['probabilidad']))
        assert logit == pytest.approx(esperado, abs=0.03)

    def test_la_explicacion_nombra_las_siete_categorias(self, api, modelo, aprendiz):
        top = api.get(f'/api/aprendices/{aprendiz.pk}/matches/?k=1').json()[0]
        assert len(top['explicacion']) == 7
        assert all(e['etiqueta'] for e in top['explicacion'])

    def test_aprendiz_inexistente_da_404(self, api, modelo):
        assert api.get('/api/aprendices/999999/matches/').status_code == 404

    @pytest.mark.parametrize('k', ['0', '99', 'abc'])
    def test_k_invalido_da_400(self, api, modelo, aprendiz, k):
        assert api.get(f'/api/aprendices/{aprendiz.pk}/matches/?k={k}').status_code == 400

    def test_sin_datos_para_entrenar_da_409_y_no_500(self, api, db):
        a = Aprendiz.objects.create(nombre='Solo', anios_experiencia=1)
        Mentor.objects.create(nombre='M', anios_experiencia=5)
        r = api.get(f'/api/aprendices/{a.pk}/matches/')
        assert r.status_code == 409
        assert 'valoraciones' in r.json()['detail']


@pytest.mark.django_db
class TestValidaciones:
    def test_aprendiz_con_horario_invalido(self, api, skills):
        r = api.post('/api/aprendices/', {'nombre': 'X', 'anios_experiencia': 2, 'horarios': ['zzz']}, format='json')
        assert r.status_code == 400 and 'horarios' in r.json()

    def test_mentor_con_cupo_fuera_de_rango(self, api, skills):
        r = api.post('/api/mentores/', {'nombre': 'X', 'anios_experiencia': 5, 'cupo': 0}, format='json')
        assert r.status_code == 400 and 'cupo' in r.json()

    def test_anios_negativos(self, api, skills):
        r = api.post('/api/aprendices/', {'nombre': 'X', 'anios_experiencia': -1}, format='json')
        assert r.status_code == 400

    def test_crear_aprendiz_valido(self, api, skills):
        r = api.post('/api/aprendices/', {
            'nombre': 'Ok', 'anios_experiencia': 1, 'horarios': ['lun-man'],
            'habilidades_buscadas': [skills['A'].pk],
        }, format='json')
        assert r.status_code == 201

    def test_valoracion_sin_campos_da_400_con_los_tres_errores(self, api, db):
        r = api.post('/api/valoraciones/', {}, format='json')
        assert r.status_code == 400
        assert set(r.json()) == {'aprendiz', 'mentor', 'puntaje'}

    @pytest.mark.parametrize('puntaje', [0, 6])
    def test_puntaje_fuera_de_rango(self, api, mundo, aprendiz, puntaje):
        r = api.post('/api/valoraciones/', {
            'aprendiz': aprendiz.pk, 'mentor': Mentor.objects.first().pk, 'puntaje': puntaje,
        }, format='json')
        assert r.status_code == 400

    def test_valoracion_congela_las_features(self, api, mundo, aprendiz):
        mentor = Mentor.objects.first()
        r = api.post('/api/valoraciones/', {'aprendiz': aprendiz.pk, 'mentor': mentor.pk, 'puntaje': 5}, format='json')
        assert r.status_code == 201
        v = Valoracion.objects.get(pk=r.json()['id'])
        assert set(v.features) == {'cobertura', 'jaccard_skills', 'horario', 'idioma', 'estilo', 'exp_ok', 'carga'}
        assert v.exito == 1


@pytest.mark.django_db
class TestAsignacion:
    def test_respeta_cupos_y_no_repite_aprendices(self, api, modelo):
        r = api.post('/api/asignacion/', {'reiniciar': True}, format='json')
        assert r.status_code == 200
        for mentor in Mentor.objects.all():
            assert mentor.asignaciones.count() <= mentor.cupo
        assert Asignacion.objects.count() == r.json()['asignados']
        assert Asignacion.objects.values('aprendiz').distinct().count() == Asignacion.objects.count()

    def test_no_asigna_por_debajo_del_umbral(self, api, modelo):
        api.post('/api/asignacion/', {'reiniciar': True, 'umbral': 0.9}, format='json')
        assert all(a.probabilidad >= 0.9 for a in Asignacion.objects.all())

    def test_asignar_pendientes_no_toca_lo_ya_asignado(self, api, modelo):
        api.post('/api/asignacion/', {'reiniciar': True}, format='json')
        antes = dict(Asignacion.objects.values_list('aprendiz_id', 'mentor_id'))
        api.post('/api/asignacion/', {}, format='json')
        assert dict(Asignacion.objects.values_list('aprendiz_id', 'mentor_id')) == antes

    def test_el_reparto_optimo_no_pierde_contra_el_voraz(self, api, modelo):
        from matchmaking.ml.predictor import matriz_probabilidades, mentores_con_carga
        aprendices = list(Aprendiz.objects.prefetch_related('habilidades_buscadas'))
        mentores = list(mentores_con_carga())
        probs = matriz_probabilidades(aprendices, mentores)
        libres = [m.cupo for m in mentores]
        voraz = 0.0
        for i in range(len(aprendices)):
            for j in probs[i].argsort()[::-1]:
                if libres[j] > 0 and probs[i][j] >= 0.5:
                    libres[j] -= 1
                    voraz += probs[i][j]
                    break
        optimo = api.post('/api/asignacion/', {'reiniciar': True}, format='json').json()['suma_probabilidad']
        assert optimo >= voraz - 1e-6

    def test_umbral_invalido(self, api, modelo):
        assert api.post('/api/asignacion/', {'umbral': 3}, format='json').status_code == 400


@pytest.mark.django_db
class TestModeloYSalud:
    def test_entrenar_endpoint(self, api, mundo):
        r = api.post('/api/modelo/entrenar/')
        assert r.status_code == 201 and r.json()['activo'] is True
        assert api.get('/api/modelo/').json()['id'] == r.json()['id']

    def test_modelo_sin_entrenar_da_404(self, api, db):
        assert api.get('/api/modelo/').status_code == 404

    def test_salud(self, api, db):
        assert api.get('/api/salud/').json() == {'estado': 'ok', 'baseDeDatos': 'ok'}

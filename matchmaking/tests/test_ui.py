import pytest
from django.urls import reverse

from matchmaking.models import Aprendiz, Asignacion, Valoracion


@pytest.mark.django_db
@pytest.mark.parametrize('nombre', ['panel', 'aprendices', 'mentores', 'asignacion', 'modelo',
                                    'aprendiz_nuevo', 'mentor_nuevo'])
def test_pantallas_responden_200(client, mundo, nombre):
    assert client.get(reverse(nombre)).status_code == 200


@pytest.mark.django_db
def test_fragmento_de_matches_muestra_tres_tarjetas(client, modelo, aprendiz):
    html = client.get(reverse('aprendiz_matches', args=[aprendiz.pk])).content.decode()
    assert html.count('<article class="match"') == 3
    assert 'Habilidades que busca' in html


@pytest.mark.django_db
def test_mentor_sin_cupo_se_marca_en_lugar_de_ocultarse(client, modelo, aprendiz):
    client.post(reverse('asignacion'), {'accion': 'reiniciar'})
    html = client.get(reverse('aprendiz_matches', args=[aprendiz.pk])).content.decode()
    assert html.count('<article class="match"') == 3


@pytest.mark.django_db
def test_asignar_desde_la_ui_con_htmx_devuelve_solo_el_fragmento(client, modelo):
    r = client.post(reverse('asignacion'), {'accion': 'reiniciar'}, HTTP_HX_REQUEST='true')
    assert r.status_code == 200
    assert '<html' not in r.content.decode()
    assert Asignacion.objects.exists()


@pytest.mark.django_db
def test_valorar_requiere_mentor_asignado(client, modelo, aprendiz):
    antes = Valoracion.objects.filter(aprendiz=aprendiz).count()
    r = client.post(reverse('aprendiz_valorar', args=[aprendiz.pk]), {'puntaje': '5'})
    assert r.status_code == 400
    assert Valoracion.objects.filter(aprendiz=aprendiz).count() == antes


@pytest.mark.django_db
def test_valorar_guarda_la_valoracion(client, modelo):
    client.post(reverse('asignacion'), {'accion': 'reiniciar'})
    asignado = Aprendiz.objects.filter(asignacion__isnull=False).first()
    antes = Valoracion.objects.filter(aprendiz=asignado).count()
    r = client.post(reverse('aprendiz_valorar', args=[asignado.pk]), {'puntaje': '4'})
    assert r.status_code == 200
    assert Valoracion.objects.filter(aprendiz=asignado).count() == antes + 1


@pytest.mark.django_db
@pytest.mark.parametrize('puntaje', ['0', '6', 'x', ''])
def test_valorar_rechaza_puntajes_invalidos(client, modelo, puntaje):
    client.post(reverse('asignacion'), {'accion': 'reiniciar'})
    asignado = Aprendiz.objects.filter(asignacion__isnull=False).first()
    r = client.post(reverse('aprendiz_valorar', args=[asignado.pk]), {'puntaje': puntaje})
    assert r.status_code == 400


@pytest.mark.django_db
def test_registrar_aprendiz_desde_el_formulario(client, skills):
    r = client.post(reverse('aprendiz_nuevo'), {
        'nombre': 'Nuevo', 'anios_experiencia': 1, 'habilidades_buscadas': [skills['A'].pk],
        'horarios': ['lun-man'], 'idiomas': ['es'], 'estilos': ['practico'],
    })
    assert r.status_code == 302
    assert Aprendiz.objects.filter(nombre='Nuevo').exists()


@pytest.mark.django_db
def test_formulario_exige_al_menos_una_habilidad(client, skills):
    r = client.post(reverse('aprendiz_nuevo'), {'nombre': 'Nuevo', 'anios_experiencia': 1})
    assert r.status_code == 200
    assert 'Elige al menos una habilidad' in r.content.decode()
    assert not Aprendiz.objects.filter(nombre='Nuevo').exists()


@pytest.mark.django_db
def test_pagina_del_modelo_y_panel_muestran_las_metricas(client, modelo):
    for nombre in ('modelo', 'panel'):
        html = client.get(reverse(nombre)).content.decode()
        assert 'ROC-AUC' in html
        assert str(modelo.metricas['modelo']['roc_auc']).replace('.', ',') in html

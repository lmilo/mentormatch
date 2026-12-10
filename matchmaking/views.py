from itertools import groupby

from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .forms import (
    ETIQUETAS_DIA,
    ETIQUETAS_ESTILO,
    ETIQUETAS_FRANJA,
    ETIQUETAS_IDIOMA,
    AprendizForm,
    MentorForm,
)
from .ml import predictor
from .ml.asignacion import asignar_pendientes, reiniciar_y_asignar
from .ml.entrenamiento import DatosInsuficientes, entrenar
from .ml.features import construir_features
from .models import DIAS, FRANJAS, Aprendiz, Asignacion, Mentor, Skill, Valoracion


def _skills_por_area():
    return [(Skill.Area(area).label, list(items))
            for area, items in groupby(Skill.objects.all(), key=lambda s: s.area)]


def _rejilla_horarios():
    """Filas por franja y columnas por dia, para dibujar la rejilla de horarios."""
    return {
        'dias': [ETIQUETAS_DIA[d] for d in DIAS],
        'filas': [
            {'franja': ETIQUETAS_FRANJA[f], 'celdas': [f'{d}-{f}' for d in DIAS]}
            for f in FRANJAS
        ],
    }


def _contexto_form(form, titulo):
    campo_skills = 'habilidades' if 'habilidades' in form.fields else 'habilidades_buscadas'

    def seleccion(campo):
        return {str(v) for v in (form[campo].value() or [])}

    return {
        'form': form, 'titulo': titulo, 'skills_por_area': _skills_por_area(),
        'campo_skills': campo_skills, 'sel_skills': seleccion(campo_skills),
        'sel_horarios': seleccion('horarios'), 'sel_idiomas': seleccion('idiomas'),
        'sel_estilos': seleccion('estilos'),
        'rejilla': _rejilla_horarios(),
        'idiomas': ETIQUETAS_IDIOMA.items(), 'estilos': ETIQUETAS_ESTILO.items(),
        'es_mentor': campo_skills == 'habilidades',
    }


def panel(request):
    version = predictor.version_activa()
    return render(request, 'matchmaking/panel.html', {
        'n_mentores': Mentor.objects.count(),
        'n_aprendices': Aprendiz.objects.count(),
        'n_asignados': Asignacion.objects.count(),
        'n_valoraciones': Valoracion.objects.count(),
        'version': version,
        'primer_aprendiz': Aprendiz.objects.order_by('nombre').first(),
    })


def aprendices(request):
    lista = Aprendiz.objects.select_related('asignacion__mentor').order_by('nombre')
    return render(request, 'matchmaking/aprendices.html', {'aprendices': lista})


def mentores(request):
    lista = Mentor.objects.annotate(carga_actual=Count('asignaciones')).order_by('nombre')
    return render(request, 'matchmaking/mentores.html', {'mentores': lista})


def _guardar_perfil(request, clase_form, titulo, destino):
    form = clase_form(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        objeto = form.save()
        messages.success(request, f'{objeto.nombre} quedó registrado.')
        return redirect(destino)
    return render(request, 'matchmaking/perfil_form.html', _contexto_form(form, titulo))


@require_http_methods(['GET', 'POST'])
def aprendiz_nuevo(request):
    return _guardar_perfil(request, AprendizForm, 'Nuevo aprendiz', 'aprendices')


@require_http_methods(['GET', 'POST'])
def mentor_nuevo(request):
    return _guardar_perfil(request, MentorForm, 'Nuevo mentor', 'mentores')


def aprendiz_detalle(request, pk):
    aprendiz = get_object_or_404(
        Aprendiz.objects.select_related('asignacion__mentor').prefetch_related('habilidades_buscadas'),
        pk=pk,
    )
    return render(request, 'matchmaking/aprendiz_detalle.html', {'aprendiz': aprendiz})


def aprendiz_matches(request, pk):
    """Fragmento htmx: top-3 mentores con la explicacion por categoria."""
    aprendiz = get_object_or_404(Aprendiz.objects.prefetch_related('habilidades_buscadas'), pk=pk)
    try:
        ranking = predictor.mejores_matches(aprendiz, k=3, solo_con_cupo=False)
    except predictor.SinModelo as exc:
        return render(request, 'matchmaking/_aviso.html', {'mensaje': str(exc)})

    # Escala comun para que las barras de los tres mentores sean comparables.
    maximo = max((abs(e['contribucion']) for r in ranking for e in r['explicacion']), default=1) or 1
    for r in ranking:
        r['libres'] = max(r['mentor'].cupo - r['mentor'].carga_actual, 0)
        for e in r['explicacion']:
            e['ancho'] = round(abs(e['contribucion']) / maximo * 100)
            e['positiva'] = e['contribucion'] >= 0
    return render(request, 'matchmaking/_matches.html', {'aprendiz': aprendiz, 'ranking': ranking})


@require_POST
def aprendiz_valorar(request, pk):
    aprendiz = get_object_or_404(Aprendiz.objects.prefetch_related('habilidades_buscadas'), pk=pk)
    asignacion = getattr(aprendiz, 'asignacion', None)
    try:
        puntaje = int(request.POST.get('puntaje', ''))
    except ValueError:
        puntaje = 0
    if asignacion is None or not 1 <= puntaje <= 5:
        return render(request, 'matchmaking/_aviso.html', {
            'mensaje': 'Necesitas un mentor asignado y un puntaje de 1 a 5.',
        }, status=400)
    mentor = Mentor.objects.prefetch_related('habilidades').get(pk=asignacion.mentor_id)
    Valoracion.objects.create(
        aprendiz=aprendiz, mentor=mentor, puntaje=puntaje,
        features=construir_features(aprendiz, mentor),
    )
    return render(request, 'matchmaking/_aviso.html', {
        'mensaje': f'Valoración de {puntaje}/5 guardada. Reentrena el modelo para que la use.',
        'ok': True,
    })


def _contexto_asignacion():
    return {
        'asignaciones': Asignacion.objects.select_related('aprendiz', 'mentor').order_by('aprendiz__nombre'),
        'pendientes': Aprendiz.objects.filter(asignacion__isnull=True).count(),
    }


@require_http_methods(['GET', 'POST'])
def asignacion(request):
    resultado = error = None
    if request.method == 'POST':
        funcion = reiniciar_y_asignar if request.POST.get('accion') == 'reiniciar' else asignar_pendientes
        try:
            resultado = funcion()
        except predictor.SinModelo as exc:
            error = str(exc)
        if request.headers.get('HX-Request'):
            return render(request, 'matchmaking/_asignacion_tabla.html',
                          {**_contexto_asignacion(), 'resultado': resultado, 'error': error})
    return render(request, 'matchmaking/asignacion.html',
                  {**_contexto_asignacion(), 'resultado': resultado, 'error': error})


@require_http_methods(['GET', 'POST'])
def modelo(request):
    error = None
    if request.method == 'POST':
        try:
            entrenar()
            messages.success(request, 'Modelo reentrenado. La nueva versión ya está activa.')
            return redirect('modelo')
        except DatosInsuficientes as exc:
            error = str(exc)
    from .models import ModelVersion
    return render(request, 'matchmaking/modelo.html', {
        'version': predictor.version_activa(),
        'historial': ModelVersion.objects.only('id', 'creada', 'n_muestras', 'metricas')[:8],
        'error': error,
    })

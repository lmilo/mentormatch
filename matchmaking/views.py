from rest_framework import viewsets
from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound
from rest_framework.response import Response

from .models import Person, Preference
from .serializers import PersonSerializer, PreferenceSerializer
from .ml.features import construir_features
from .ml.predictor import predecir_match


class PreferenceViewSet(viewsets.ModelViewSet):
    queryset = Preference.objects.all()
    serializer_class = PreferenceSerializer


class PersonViewSet(viewsets.ModelViewSet):
    queryset = Person.objects.prefetch_related('preferencias').all()
    serializer_class = PersonSerializer


def _get_person(person_id):
    try:
        return Person.objects.prefetch_related('preferencias').get(id=person_id)
    except Person.DoesNotExist:
        raise NotFound(f'No existe la persona con id={person_id}.')


@api_view(['POST'])
def predict_match(request):
    p1 = _get_person(request.data['persona1_id'])
    p2 = _get_person(request.data['persona2_id'])

    features = construir_features(p1, p2)
    resultado = predecir_match(features)

    return Response({
        'persona1': p1.nombre,
        'persona2': p2.nombre,
        'datos_modelo': features,
        'resultado_ia': resultado,
    })


@api_view(['GET'])
def top_matches(request, person_id):
    persona_base = _get_person(person_id)
    otras = Person.objects.prefetch_related('preferencias').exclude(id=person_id)

    resultados = []
    for persona in otras:
        features = construir_features(persona_base, persona)
        resultado = predecir_match(features)
        resultados.append({
            'persona_id': persona.id,
            'persona': persona.nombre,
            'probabilidad': resultado['probabilidad'],
            'match': resultado['match'],
        })

    resultados.sort(key=lambda x: x['probabilidad'], reverse=True)
    return Response(resultados)

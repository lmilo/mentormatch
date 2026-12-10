from django.db import connection
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, throttle_classes
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from .ml import predictor
from .ml.asignacion import asignar_pendientes, reiniciar_y_asignar
from .ml.entrenamiento import DatosInsuficientes, entrenar
from .models import Aprendiz, Asignacion, Mentor, Skill
from .serializers import (
    AprendizSerializer,
    AsignacionSerializer,
    AsignarEntrada,
    MatchesEntrada,
    MentorSerializer,
    ModelVersionSerializer,
    SkillSerializer,
    ValoracionSerializer,
)


class LimiteEscritura(AnonRateThrottle):
    """Demo publica: acota las operaciones costosas (entrenar, asignar)."""
    rate = '20/min'


class SkillViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Skill.objects.all()
    serializer_class = SkillSerializer
    pagination_class = None


class MentorViewSet(viewsets.ModelViewSet):
    queryset = Mentor.objects.prefetch_related('habilidades')
    serializer_class = MentorSerializer


class AprendizViewSet(viewsets.ModelViewSet):
    queryset = Aprendiz.objects.prefetch_related('habilidades_buscadas')
    serializer_class = AprendizSerializer

    @action(detail=True, methods=['get'])
    def matches(self, request, pk=None):
        """Mejores mentores del aprendiz con la explicacion por categoria."""
        try:
            aprendiz = self.get_queryset().get(pk=pk)
        except Aprendiz.DoesNotExist:
            raise NotFound(f'No existe el aprendiz con id={pk}.') from None
        entrada = MatchesEntrada(data=request.query_params)
        entrada.is_valid(raise_exception=True)
        try:
            ranking = predictor.mejores_matches(aprendiz, k=entrada.validated_data['k'])
        except predictor.SinModelo as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response([
            {
                'mentor_id': r['mentor'].pk,
                'mentor': r['mentor'].nombre,
                'probabilidad': r['probabilidad'],
                'explicacion': r['explicacion'],
            }
            for r in ranking
        ])


@api_view(['GET'])
def asignaciones(request):
    qs = Asignacion.objects.select_related('aprendiz', 'mentor').order_by('aprendiz__nombre')
    return Response(AsignacionSerializer(qs, many=True).data)


@api_view(['POST'])
@throttle_classes([LimiteEscritura])
def asignar(request):
    entrada = AsignarEntrada(data=request.data)
    entrada.is_valid(raise_exception=True)
    d = entrada.validated_data
    try:
        funcion = reiniciar_y_asignar if d['reiniciar'] else asignar_pendientes
        return Response(funcion(d['umbral']))
    except predictor.SinModelo as exc:
        return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)


@api_view(['POST'])
def valoraciones(request):
    serializer = ValoracionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def modelo(request):
    version = predictor.version_activa()
    if version is None:
        return Response({'detail': 'No hay modelo entrenado.'}, status=status.HTTP_404_NOT_FOUND)
    return Response(ModelVersionSerializer(version).data)


@api_view(['POST'])
@throttle_classes([LimiteEscritura])
def entrenar_modelo(request):
    try:
        version = entrenar()
    except DatosInsuficientes as exc:
        return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)
    return Response(ModelVersionSerializer(version).data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def salud(request):
    with connection.cursor() as cursor:
        cursor.execute('SELECT 1')
    return Response({'estado': 'ok', 'baseDeDatos': 'ok'})

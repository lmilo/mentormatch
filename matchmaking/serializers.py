from rest_framework import serializers

from .ml.features import construir_features
from .models import (
    ESTILOS,
    HORARIOS,
    IDIOMAS,
    Aprendiz,
    Asignacion,
    Mentor,
    ModelVersion,
    Skill,
    Valoracion,
)


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ['id', 'area', 'nombre']


def _lista_en(permitidos: list[str]):
    return serializers.ListField(
        child=serializers.ChoiceField(choices=permitidos), allow_empty=True, required=False,
    )


class PerfilSerializer(serializers.ModelSerializer):
    horarios = _lista_en(HORARIOS)
    idiomas = _lista_en(IDIOMAS)
    estilos = _lista_en(ESTILOS)


class MentorSerializer(PerfilSerializer):
    class Meta:
        model = Mentor
        fields = ['id', 'nombre', 'anios_experiencia', 'cupo', 'habilidades',
                  'horarios', 'idiomas', 'estilos']


class AprendizSerializer(PerfilSerializer):
    class Meta:
        model = Aprendiz
        fields = ['id', 'nombre', 'anios_experiencia', 'objetivo', 'habilidades_buscadas',
                  'horarios', 'idiomas', 'estilos']


class AsignacionSerializer(serializers.ModelSerializer):
    aprendiz_nombre = serializers.CharField(source='aprendiz.nombre', read_only=True)
    mentor_nombre = serializers.CharField(source='mentor.nombre', read_only=True)

    class Meta:
        model = Asignacion
        fields = ['id', 'aprendiz', 'aprendiz_nombre', 'mentor', 'mentor_nombre', 'probabilidad']


class ValoracionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Valoracion
        fields = ['id', 'aprendiz', 'mentor', 'puntaje', 'features']
        read_only_fields = ['features']

    def create(self, datos):
        # Las features se congelan al momento de la sesion.
        aprendiz = Aprendiz.objects.prefetch_related('habilidades_buscadas').get(pk=datos['aprendiz'].pk)
        mentor = Mentor.objects.prefetch_related('habilidades').get(pk=datos['mentor'].pk)
        return Valoracion.objects.create(
            aprendiz=aprendiz, mentor=mentor, puntaje=datos['puntaje'],
            features=construir_features(aprendiz, mentor),
        )


class ModelVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModelVersion
        fields = ['id', 'creada', 'n_muestras', 'semilla', 'activo', 'metricas', 'coeficientes']


class AsignarEntrada(serializers.Serializer):
    reiniciar = serializers.BooleanField(default=False)
    umbral = serializers.FloatField(default=0.5, min_value=0.0, max_value=1.0)


class MatchesEntrada(serializers.Serializer):
    k = serializers.IntegerField(default=3, min_value=1, max_value=20)

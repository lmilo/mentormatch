from rest_framework import serializers

from .models import Person, Preference


class PreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Preference
        fields = ['id', 'categoria', 'nombre']


class PersonSerializer(serializers.ModelSerializer):
    # Lectura: preferencias anidadas con su categoría y nombre.
    preferencias = PreferenceSerializer(many=True, read_only=True)
    # Escritura: lista de ids de preferencias existentes.
    preferencia_ids = serializers.PrimaryKeyRelatedField(
        queryset=Preference.objects.all(),
        many=True,
        write_only=True,
        source='preferencias',
        required=False,
    )

    class Meta:
        model = Person
        fields = ['id', 'nombre', 'edad', 'preferencias', 'preferencia_ids']

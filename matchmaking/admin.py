from django.contrib import admin

from .models import Person, Preference, MatchTraining


@admin.register(Preference)
class PreferenceAdmin(admin.ModelAdmin):
    list_display = ('categoria', 'nombre')
    list_filter = ('categoria',)
    search_fields = ('nombre',)


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'edad')
    search_fields = ('nombre',)
    filter_horizontal = ('preferencias',)


@admin.register(MatchTraining)
class MatchTrainingAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'edad_diff', 'sim_musica', 'sim_deporte',
        'sim_hobby', 'sim_mascota', 'sim_interes', 'sim_personalidad', 'match',
    )
    list_filter = ('match',)

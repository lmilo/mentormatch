from django.contrib import admin

from .models import Aprendiz, Asignacion, Mentor, ModelVersion, Skill, Valoracion

admin.site.register([Skill, Mentor, Aprendiz, Asignacion, Valoracion])


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ('id', 'creada', 'n_muestras', 'activo')
    exclude = ('artefacto',)
    readonly_fields = ('metricas', 'coeficientes')

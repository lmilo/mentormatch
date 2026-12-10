from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import api, views

router = DefaultRouter()
router.register('skills', api.SkillViewSet)
router.register('mentores', api.MentorViewSet)
router.register('aprendices', api.AprendizViewSet)

api_patterns = [
    path('', include(router.urls)),
    path('asignaciones/', api.asignaciones),
    path('asignacion/', api.asignar),
    path('valoraciones/', api.valoraciones),
    path('modelo/', api.modelo),
    path('modelo/entrenar/', api.entrenar_modelo),
    path('salud/', api.salud),
]

ui_patterns = [
    path('', views.panel, name='panel'),
    path('aprendices/', views.aprendices, name='aprendices'),
    path('aprendices/nuevo/', views.aprendiz_nuevo, name='aprendiz_nuevo'),
    path('aprendices/<int:pk>/', views.aprendiz_detalle, name='aprendiz_detalle'),
    path('aprendices/<int:pk>/matches/', views.aprendiz_matches, name='aprendiz_matches'),
    path('aprendices/<int:pk>/valorar/', views.aprendiz_valorar, name='aprendiz_valorar'),
    path('mentores/', views.mentores, name='mentores'),
    path('mentores/nuevo/', views.mentor_nuevo, name='mentor_nuevo'),
    path('asignacion/', views.asignacion, name='asignacion'),
    path('modelo/', views.modelo, name='modelo'),
]

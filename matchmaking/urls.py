from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    PersonViewSet,
    PreferenceViewSet,
    predict_match,
    top_matches,
)

router = DefaultRouter()
router.register(r'persons', PersonViewSet)
router.register(r'preferences', PreferenceViewSet)

urlpatterns = router.urls + [
    path('predict-match/', predict_match),
    path('top-matches/<int:person_id>/', top_matches),
]

from django.contrib import admin
from django.urls import include, path

from matchmaking.urls import api_patterns, ui_patterns

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(api_patterns)),
    path('', include(ui_patterns)),
]

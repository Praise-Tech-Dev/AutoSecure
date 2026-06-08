"""
Alerts App Internal Routing Mapping (backend/alerts/urls.py)

Registers alert REST resource interfaces and exposes them on modular subpaths.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AlertViewSet

router = DefaultRouter()
router.register(r'alerts', AlertViewSet, basename='alert')

urlpatterns = [
    # Exposes endpoints on: http://localhost:8000/api/alerts/
    path('api/', include(router.urls)),
]
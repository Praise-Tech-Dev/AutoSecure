"""
Handles internal routing for the detection application. Wires up our Django REST viewsets to app-specific API paths using DRF's DefaultRouter.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AlertViewSet

# Initialize DRF's automated router
# This automatically handles generating cleanly-formed API endpoints, 
# appending trailing slashes, and mapping standard HTTP methods (GET, PATCH, etc.).
router = DefaultRouter()

# Register the 'alerts' ViewSet
# URL Pattern generated: /api/alerts/ and /api/alerts/<id>/
router.register(r'alerts', AlertViewSet, basename='alert')

urlpatterns = [
    # Include all router-generated endpoints under the '/api' prefix
    path('api/', include(router.urls)),
]
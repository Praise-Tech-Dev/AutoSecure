"""
Alerts App Internal Routing Mapping (backend/alerts/urls.py)

Registers alert REST resource interfaces and exposes them on modular subpaths.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AlertViewSet,
    CameraViewSet,
    DetectionLogViewSet,
    AlertScreenshotViewSet,
    upload_video,
    start_camera,
    stop_camera,
)

router = DefaultRouter()
router.register(r'cameras', CameraViewSet, basename='camera')
router.register(r'detections', DetectionLogViewSet, basename='detection')
router.register(r'screenshots', AlertScreenshotViewSet, basename='screenshot')
router.register(r'alerts', AlertViewSet, basename='alert')

urlpatterns = [
    # Exposes endpoints on: http://localhost:8000/api/
    # - /api/cameras/ (GET, POST, PATCH, DELETE)
    # - /api/detections/ (GET, filtering)
    # - /api/screenshots/ (GET)
    # - /api/alerts/ (GET, POST, PATCH, DELETE)
    # - /api/upload-video/ (POST, multipart/form-data)
    # - /api/docs/ (Swagger UI documentation)
    # - /api/redoc/ (ReDoc documentation)
    # - /api/schema/ (OpenAPI JSON schema)
    path('api/', include(router.urls)),
    path('api/upload-video/', upload_video, name='upload-video'),
]
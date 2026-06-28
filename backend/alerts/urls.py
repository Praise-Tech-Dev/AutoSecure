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
    live_stream,
    upload_video,
    start_camera,
    stop_camera,
    process_video,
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
    path('api/process-video/<int:video_id>/', process_video, name='process-video'),
    path("api/live-stream/<int:camera_id>/", live_stream, name="live-stream"),

    path("api/start-camera/", start_camera, name="start-camera"),
    path("api/stop-camera/", stop_camera, name="stop-camera"),
]
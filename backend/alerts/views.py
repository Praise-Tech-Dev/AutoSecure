"""
Django REST API View Controller

Declares high-performance endpoint routes mapping to your relational models.
Supports listing all alerts, fetching detailed views, and triaging statuses.
"""

# from django.core.files.uploadedfile import InMemoryUploadedFile
from rest_framework import viewsets, status, filters
from rest_framework.decorators import action, api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.pagination import PageNumberPagination
from drf_spectacular.utils import extend_schema
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
import django_filters
from .models import Alert, Camera, DetectionLog, AlertScreenshot, UploadedVideo
from .serializers import (
    AlertSerializer,
    CameraSerializer,
    DetectionLogSerializer,
    AlertScreenshotSerializer,
    UploadedVideoSerializer,
    VideoUploadRequestSerializer,
    CameraControlRequestSerializer,
    ProcessVideoResponseSerializer,
)

from django.http import StreamingHttpResponse
from alerts.models import Camera

class CameraViewSet(viewsets.ModelViewSet):
    """
    API endpoint for managing surveillance cameras.
    
    Supports CRUD operations on camera configurations:
    - List all active/inactive cameras
    - Retrieve specific camera details
    - Register new camera feeds
    - Update stream sources or active status
    - Delete camera configurations
    
    Useful for frontend dashboard to display available camera feeds.
    """
    queryset = Camera.objects.all()
    serializer_class = CameraSerializer

    def list(self, request, *args, **kwargs):
        print(Camera.objects.values())
        return super().list(request, *args, **kwargs)
    # queryset = Camera.objects.all()
    # serializer_class = CameraSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['is_active']
    search_fields = ['name']


class DetectionPagination(PageNumberPagination):
    page_size = 100
    page_size_query_param = "page_size"
    max_page_size = 500

class DetectionLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only API endpoint for high-frequency detection telemetry.
    
    Returns all detected object frames for analytical queries:
    - Filter by camera, object class, confidence threshold
    - Order by timestamp for temporal analysis
    - Export detection patterns for thesis reporting (FR-3.3)
    
    **Note:** Data is automatically logged by run_perception.py.
    Frontend can query this for performance analytics and trend analysis.
    """
    queryset = DetectionLog.objects.all().order_by('-timestamp')
    serializer_class = DetectionLogSerializer
    pagination_class = DetectionPagination
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['camera', 'object_class']
    ordering_fields = ['timestamp', 'confidence']


class AlertScreenshotViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only API endpoint for alert screenshot artifacts.
    
    Provides explainability for security events:
    - Retrieve frame captures from alert moments
    - Link images to alert evaluations
    - Support evidence-based triaging (FR-6.1)
    
    **Note:** Screenshots are auto-captured when run_perception.py
    detects a breach and saves the Alert.
    """
    queryset = AlertScreenshot.objects.all()
    serializer_class = AlertScreenshotSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['alert']


class AlertFilter(django_filters.FilterSet):
    camera_id = django_filters.NumberFilter(field_name='camera__id', lookup_expr='exact')

    class Meta:
        model = Alert
        fields = ['status', 'alert_type', 'camera_id']


class AlertViewSet(viewsets.ModelViewSet):
    """
    Full-featured API endpoint for security alert management.
    
    **GET** - Retrieve alerts:
      - List all alerts (paginated)
      - Filter by status, camera, alert_type
      - Search by notes or evaluation tags
      - Order by timestamp, confidence
    
    **POST** - Create new alerts:
      - Manual alert creation for system testing
      - Automatically created by run_perception.py on rule breach
    
    **PATCH/PUT** - Update alert triage:
      - Change status (New → Under Review → Resolved)
      - Add evaluation tags (Valid Threat, False Alarm, etc.)
      - Add security personnel notes
    
    **DELETE** - Remove alerts (use sparingly for audit trail)
    
    **Custom Actions:**
    - POST /alerts/reset/ — Clear all alerts (testing only)
    - GET /alerts/{id}/screenshot/ — Retrieve linked screenshot metadata
    
    Real-time sync with frontend dashboard for incident response.
    """
    queryset = Alert.objects.all().order_by('-timestamp')
    serializer_class = AlertSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = AlertFilter
    search_fields = ['notes', 'actor_class']
    ordering_fields = ['timestamp', 'confidence_at_trigger']

    @action(detail=False, methods=['POST'], url_path='reset')
    def reset_database(self, request):
        """
        Clears all recorded alerts from the database cleanly.
        **WARNING:** Use only for development/testing. This is destructive.
        Allows instant visual reset during integration testing.
        """
        Alert.objects.all().delete()
        return Response(
            {"status": "Alert tables successfully flushed."}, 
            status=status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['GET'], url_path='screenshot')
    def get_screenshot(self, request, pk=None):
        """
        Retrieve screenshot metadata linked to a specific alert.
        Returns image_path and captured_at timestamp.
        """
        alert = self.get_object()
        try:
            screenshot = alert.screenshot
            serializer = AlertScreenshotSerializer(screenshot)
            return Response(serializer.data)
        except AlertScreenshot.DoesNotExist:
            return Response(
                {"detail": "No screenshot captured for this alert."},
                status=status.HTTP_404_NOT_FOUND
            )


@extend_schema(
    # request={
    #     'multipart/form-data': VideoUploadRequestSerializer
    # },
    request=VideoUploadRequestSerializer,

    responses={
        201: UploadedVideoSerializer,
        400: "Missing video_file or bad multipart data structure."
    },
    description="Uploads a pre-recorded facility video file for subsequent perception processing.",
    operation_id="upload_video"
)
@api_view(['POST'])
@parser_classes([MultiPartParser, FormParser]) # Tells Swagger to show a "Choose File" upload button
@permission_classes([AllowAny])
def upload_video(request):
    from detection.processing import process_uploaded_video

    video_file = request.FILES.get('video_file')
    if not video_file:
        return Response(
            {'detail': 'video_file is required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Enforce a strict 5MB size limit (5 * 1024 * 1024 bytes)
    max_size_bytes = 5 * 1024 * 1024
    if video_file.size > max_size_bytes:
        current_size_mb = video_file.size / (1024 * 1024)
        return Response(
            {
                'detail': f'File exceeds maximum allowed upload size limit of 5.00MB. '
                          f'(Your file size: {current_size_mb:.2f}MB).'
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    
    uploaded_video = UploadedVideo.objects.create(
        file=video_file,
        file_name=video_file.name,
        status='Ready for processing',
    )

    return Response(
        {
            'file_id': uploaded_video.id,
            'file_name': uploaded_video.file_name,
            'status': uploaded_video.status,
        },
        status=status.HTTP_201_CREATED,
    )


@extend_schema(
    request=CameraControlRequestSerializer,
    responses={
        200: "Stream state changed successfully",
        400: "camera_id is required",
        404: "Camera not found"
    },
    description="Activates the stream and begins perception logic processing for the designated camera feed.",
    operation_id="start_camera"
)
@api_view(['POST'])
@permission_classes([AllowAny])
def start_camera(request):
    camera_id = request.data.get('camera_id')
    if camera_id is None:
        return Response(
            {'detail': 'camera_id is required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        camera = Camera.objects.get(id=camera_id)
        camera.is_active = True
        camera.save()
        return Response({'status': 'Stream state changed successfully'})
    except Camera.DoesNotExist:
        return Response(
            {'detail': 'Camera not found.'},
            status=status.HTTP_404_NOT_FOUND,
        )


@extend_schema(
    request=CameraControlRequestSerializer,
    responses={
        200: "Stream state changed successfully",
        400: "camera_id is required",
        404: "Camera not found"
    },
    description="Deactivates and freezes the designated camera stream feed.",
    operation_id="stop_camera"
)
@api_view(['POST'])
@permission_classes([AllowAny])
def stop_camera(request):
    camera_id = request.data.get('camera_id')
    if not camera_id:
        return Response(
            {'detail': 'camera_id is required.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        camera = Camera.objects.get(id=camera_id)
        camera.is_active = False
        camera.save()
        return Response({'status': 'Stream state changed successfully'})
    except Camera.DoesNotExist:
        return Response(
            {'detail': 'Camera not found.'},
            status=status.HTTP_404_NOT_FOUND,
        )
    

@extend_schema(
    responses={
        200: ProcessVideoResponseSerializer
    },
    description="Processes an uploaded video and runs object detection and security rule evaluation.",
    operation_id="process_video"
)
@api_view(['POST'])
@permission_classes([AllowAny])
def process_video(request, video_id):
    from detection.processing import process_uploaded_video
    try:
        video = UploadedVideo.objects.get(id=video_id)
    except UploadedVideo.DoesNotExist:
        return Response(
            {"detail": "Video not found"},
            status=404
        )

    result = process_uploaded_video(video.file.path)

    return Response({
        "status": "completed",
        "video_id": video.id,
        **result
    })


@extend_schema(
    responses={
        200: OpenApiTypes.BINARY,
    },
    description="""
Streams a live MJPEG video feed with real-time object detection and security alert overlays.
""",
)
@api_view(["GET"])
@permission_classes([AllowAny])
def live_stream(request, camera_id):
    """
    Streams live video feed from the specified camera.
    
    Args:
        request: Django HTTP request object
        camera_id: ID of the camera to stream

    """
    from detection.live_stream import generate_live_stream

    camera = Camera.objects.get(id=camera_id)

    return StreamingHttpResponse(
        generate_live_stream(camera),
        content_type="multipart/x-mixed-replace; boundary=frame",
    )
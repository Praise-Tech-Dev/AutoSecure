"""
Handles converting complex Django Model instances into standard JSON payloads
and validating incoming requests from the React frontend.
"""

from rest_framework import serializers
from .models import Alert, Camera, DetectionLog, AlertScreenshot, UploadedVideo
import json


class CameraSerializer(serializers.ModelSerializer):
    """
    Serializes Camera metadata for device registration and monitoring.
    Used by frontend to display active camera feeds and their configurations.
    """
    class Meta:
        model = Camera
        fields = ['id', 'name', 'stream_source', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class DetectionLogSerializer(serializers.ModelSerializer):
    """
    High-frequency detection telemetry for analytical queries.
    Logs every detected object frame for thesis reporting (FR-3.3).
    """
    bbox_coordinates_parsed = serializers.SerializerMethodField()
    
    class Meta:
        model = DetectionLog
        fields = [
            'id',
            'camera',
            'object_class',
            'confidence',
            'bbox_coordinates',
            'bbox_coordinates_parsed',
            'timestamp',
        ]
        read_only_fields = ['id', 'timestamp']
    
    def get_bbox_coordinates_parsed(self, obj) -> list:
        """Parse stringified bbox JSON for frontend visualization."""
        try:
            return json.loads(obj.bbox_coordinates)
        except Exception:
            return []


class AlertScreenshotSerializer(serializers.ModelSerializer):
    """
    Screenshot metadata linked to alert events.
    Provides explainability and visual evidence for security triaging (FR-6.1).
    """
    class Meta:
        model = AlertScreenshot
        fields = ['id', 'alert', 'image_path', 'captured_at']
        read_only_fields = ['id', 'captured_at']


class UploadedVideoSerializer(serializers.ModelSerializer):
    class Meta:
        model = UploadedVideo
        fields = ['id', 'file_name', 'status', 'uploaded_at']
        read_only_fields = ['id', 'status', 'uploaded_at']
class VideoUploadRequestSerializer(serializers.Serializer):
    """
    Declares the multipart/form-data payload schema for uploads.
    """
    video_file = serializers.FileField(
        help_text="The MP4 or AVI video file to upload for system perception processing.",
        use_url=False
    )

class CameraControlRequestSerializer(serializers.Serializer):
    """
    Declares the JSON payload schema for starting/stopping camera feeds.
    """
    camera_id = serializers.IntegerField(
        help_text="The ID of the target Camera model instance to control."
    )

class ProcessVideoResponseSerializer(serializers.Serializer):
    status = serializers.CharField()
    video_id = serializers.IntegerField()
    detections = serializers.IntegerField()
    alerts = serializers.IntegerField()

class AlertSerializer(serializers.ModelSerializer):
    """
    Serializes security alert events with full context.
    Provides parsed coordinates and linked screenshot for dashboard visualization.
    Supports real-time triage workflows and historical analysis.
    """
    bbox_trigger_parsed = serializers.SerializerMethodField()
    screenshot = AlertScreenshotSerializer(read_only=True)
    screenshot_url = serializers.SerializerMethodField()
    camera_name = serializers.SerializerMethodField()

    class Meta:
        model = Alert
        fields = [
            'id',
            'camera',
            'camera_name',
            'alert_type',
            'timestamp',
            'confidence_at_trigger',
            'status',
            'evaluation_tag',
            'notes',
            'actor_class',
            'bbox_trigger',
            'bbox_trigger_parsed',
            'screenshot_url',
            'screenshot',
        ]
        read_only_fields = ['id', 'timestamp', 'screenshot']

    def get_camera_name(self, obj) -> str:
        return getattr(obj.camera, 'name', obj.camera_name or '')

    def get_screenshot_url(self, obj) -> str:
        if hasattr(obj, 'screenshot') and obj.screenshot:
            return obj.screenshot.image_path
        return ''

    def get_bbox_trigger_parsed(self, obj) -> list:
        """
        Safely parses stringified bounding box coordinate matrices 
        back into real numeric JSON arrays for frontend visualization.
        Format: [x_min, y_min, x_max, y_max]
        """
        try:
            return json.loads(obj.bbox_trigger)
        except Exception:
            return []
        


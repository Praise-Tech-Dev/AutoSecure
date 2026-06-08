"""
Handles converting complex Django Model instances into standard JSON payloads
and validating incoming requests from the React frontend.
"""

from rest_framework import serializers
from .models import Alert
import json


class AlertSerializer(serializers.ModelSerializer):
    """
    Serializes Django Alert model data.
    Provides parsed coordinates directly to browser-side visualizers.
    """
    bbox_trigger_parsed = serializers.SerializerMethodField()

    class Meta:
        model = Alert
        fields = [
            'id',
            'camera_id',
            'camera_name',
            'alert_type',
            'timestamp',
            'confidence_at_trigger',
            'status',
            'evaluation_tag',
            'notes',
            'actor_class',
            'bbox_trigger',
            'bbox_trigger_parsed'
        ]

    def get_bbox_trigger_parsed(self, obj) -> list:
        """
        Safely parses stringified bounding box coordinate matrices 
        back into real numeric JSON arrays for frontend visualization.
        """
        try:
            return json.loads(obj.bbox_trigger)
        except Exception:
            return []
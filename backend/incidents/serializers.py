"""
Incident Serializers Module (backend/incidents/serializers.py)
Author: Group 30 (Senior Architect & Technical Supervisor)
Date: June 2026

Serializes Incident records, providing fully nested Alert representations 
for GET operations, while accepting list IDs for write actions.
"""

from rest_framework import serializers
from .models import Incident
from alerts.models import Alert
from alerts.serializers import AlertSerializer


class IncidentSerializer(serializers.ModelSerializer):
    """
    Translates Incident instances into standard serialized JSON payloads.
    Provides nested write capabilities on Many-to-Many alerts.
    """
    # Accepts primary key IDs for write and verification validations
    associated_alerts = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Alert.objects.all(),
        required=False,
        help_text="Array of Alert UUIDs to associate with this incident."
    )

    class Meta:
        model = Incident
        fields = [
            'id',
            'title',
            'description',
            'ai_analysis',
            'severity_level',
            'status',
            'source',
            'associated_alerts',
            'created_at',
            'updated_at',
            'resolved_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'resolved_at', 'source']

    def to_representation(self, instance):
        """
        Dynamically overrides reading payloads to return fully nested Alert details,
        providing complete contextual analytics on the dashboard.
        """
        representation = super().to_representation(instance)
        # Safely run serialization over associated alerts array
        representation['associated_alerts'] = AlertSerializer(
            instance.associated_alerts.all(),
            many=True
        ).data
        return representation
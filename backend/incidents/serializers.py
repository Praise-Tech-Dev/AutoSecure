from rest_framework import serializers
from .models import Incident


class IncidentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Incident
        fields = ['id', 'title', 'description', 'severity_level', 'associated_alerts', 'created_at']
        read_only_fields = ['id', 'created_at']

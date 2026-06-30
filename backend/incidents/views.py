from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.decorators import action, api_view, permission_classes, parser_classes

from .models import Incident
from .serializers import IncidentSerializer


"""
Incident API Views (backend/incidents/views.py)
Author: Group 30 (Senior Architect & Technical Supervisor)
Date: June 2026

Declares the ModelViewSet for the incidents application, migrating complex
business logic into the Service engine. Implements robust search & filtering.
"""

from rest_framework import viewsets, status, filters
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
import django_filters

from .models import Incident
from .serializers import IncidentSerializer


class IncidentFilter(django_filters.FilterSet):
    """
    Advanced query parameters filter backend mapping for Dashboard UI.
    """
    date = django_filters.DateFilter(field_name='created_at', lookup_expr='date')
    severity = django_filters.CharFilter(field_name='severity_level', lookup_expr='exact')

    class Meta:
        model = Incident
        fields = ['status', 'severity', 'source', 'date']


class IncidentViewSet(viewsets.ModelViewSet):
    """
    ModelViewSet managing Incident telemetry.
    Supports GET, PATCH, and POST methods.
    """
    queryset = Incident.objects.all().order_by('-created_at')
    serializer_class = IncidentSerializer
    permission_classes = [AllowAny] # Set to AllowAny for frictionless testing, can be toggled to IsAuthenticated

    # Setup core search, ordering and custom django-filter backends
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = IncidentFilter
    search_fields = ['title', 'description', 'ai_analysis']
    ordering_fields = ['created_at', 'severity_level', 'status']

    def perform_create(self, serializer):
        """
        Lifecycle hook override.
        Enforces manual resource tags on manually created incidents.
        """
        serializer.save(source='Manual')

    def destroy(self, request, *args, **kwargs):
        """
        Override destroy action.
        Allows cleaning database records during presentations.
        """
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(
            {"detail": "Incident cleanly removed from the database."},
            status=status.HTTP_200_OK
        )
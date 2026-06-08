"""
Django REST API View Controller

Declares high-performance endpoint routes mapping to your relational models.
Supports listing all alerts, fetching detailed views, and triaging statuses.
"""

from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import Alert
from .serializers import AlertSerializer  # Fixed: Clean, single-dot relative import to avoid top-level package errors

class AlertViewSet(viewsets.ModelViewSet):
    """
    Exposes full REST interface capabilities (GET, POST, PATCH, DELETE) for Alerts.
    Includes built-in query handling optimizations out of the box.
    """
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer

    @action(detail=False, methods=['POST'], url_path='reset')
    def reset_database(self, request):
        """
        Clears all recorded alerts out of sqlite storage database cleanly.
        Allows instant visual resetting during live evaluation testing.
        """
        Alert.objects.all().delete()
        return Response(
            {"status": "Alert tables successfully flushed."}, 
            status=status.HTTP_200_OK
        )
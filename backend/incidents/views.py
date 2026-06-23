from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import Incident
from .serializers import IncidentSerializer


class IncidentViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    queryset = Incident.objects.all().order_by('-created_at')
    serializer_class = IncidentSerializer

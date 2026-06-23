import uuid

from django.db import models


class Incident(models.Model):
    SEVERITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    description = models.TextField()
    severity_level = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    associated_alerts = models.ManyToManyField('alerts.Alert', blank=True, related_name='incidents')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.severity_level})"

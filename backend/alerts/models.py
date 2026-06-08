import uuid
from django.db import models


class Alert(models.Model):
    """
    Relational model mapping persistent security alert events.
    Stored inside SQLite (db.sqlite3) and triaged live by frontend dashboard.
    """
    STATUS_CHOICES = [
        ('New', 'New (Unresolved)'),
        ('Under Review', 'Under Review'),
        ('Resolved', 'Resolved / Cleared'),
    ]

    EVALUATION_CHOICES = [
        ('Valid Threat', 'Valid Threat'),
        ('False Alarm', 'False Alarm'),
        ('Under Investigation', 'Under Investigation'),
        ('Resolved on Site', 'Resolved on Site'),
    ]

    # Primary key utilizing UUIDs to match modern microservice design standards
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Facility Location metadata
    camera_id = models.IntegerField(default=1)
    camera_name = models.CharField(max_length=255, default='Main Lab Server Pod & Assets')
    
    # Event Telemetry
    alert_type = models.CharField(max_length=100) # Loitering, Restricted Entry, etc.
    timestamp = models.DateTimeField(auto_now_add=True)
    confidence_at_trigger = models.FloatField() # YOLO confidence score
    
    # Dynamic Triage Parameters (Updated live by security personnel)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='New')
    evaluation_tag = models.CharField(max_length=100, choices=EVALUATION_CHOICES, null=True, blank=True)
    notes = models.TextField(blank=True, default='')
    
    # Asset Details
    actor_class = models.CharField(max_length=50, default='person') # person, monitor, laptop
    bbox_trigger = models.CharField(max_length=150, default='[]') # Stringified JSON coordinates representation

    class Meta:
        ordering = ['-timestamp'] # Retrieve newest alerts first by default

    def __str__(self):
        return f"{self.alert_type} - ID: {self.id} [{self.status}]"
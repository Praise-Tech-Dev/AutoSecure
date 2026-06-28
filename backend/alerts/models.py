import uuid
from django.db import models


class Camera(models.Model):
    name = models.CharField(max_length=255)
    stream_source = models.CharField(max_length=512, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({'active' if self.is_active else 'inactive'})"


class Alert(models.Model):
    """
    Relational model mapping persistent security alert events.
    Stored inside the configured relational database and triaged live by frontend dashboard.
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
    camera = models.ForeignKey(
        Camera,
        on_delete=models.CASCADE,
        related_name='alerts',
        null=True,
        blank=True,
        db_column='camera_id',
    )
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


class DetectionLog(models.Model):
    """
    High-frequency telemetry log for every detected object frame.
    Supports analytical queries for thesis reporting (FR-3.3).
    """
    camera = models.ForeignKey(
        Camera,
        on_delete=models.CASCADE,
        related_name='detection_logs',
    )
    
    object_class = models.CharField(max_length=50)  # person, car, etc.
    confidence = models.FloatField()  # YOLO confidence score [0, 1]
    bbox_coordinates = models.TextField()  # JSON stringified [x_min, y_min, x_max, y_max]
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['camera', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.object_class} @ {self.camera.name} ({self.confidence:.2f})"


class AlertScreenshot(models.Model):
    """
    Screenshot capture at the moment of alert trigger.
    Provides explainability for triaged security events (FR-6.1).
    """
    alert = models.OneToOneField(
        Alert,
        on_delete=models.CASCADE,
        related_name='screenshot',
    )
    
    image_path = models.CharField(max_length=512)  # Relative or absolute file path
    captured_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Screenshot for alert {self.alert.id}"


class UploadedVideo(models.Model):
    file = models.FileField(upload_to='uploaded_videos/')
    file_name = models.CharField(max_length=255)
    status = models.CharField(max_length=50, default='Ready for processing')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    processing_summary = models.TextField(blank=True, default='')

    def __str__(self):
        return f"{self.file_name} ({self.status})"
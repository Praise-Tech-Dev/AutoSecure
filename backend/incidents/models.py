"""
Incident Relational Schema Model (backend/incidents/models.py)
Author: Group 30 (Senior Architect & Technical Supervisor)
Date: June 2026

Declares the extended database model representing security incidents.
Maintains state workflows, threat sources, and deterministic analytical metrics.
"""

import uuid
from django.db import models
from django.utils import timezone


class Incident(models.Model):
    """
    Intelligent system incident aggregator.
    Represents correlated security alerts grouped by spatial-temporal indicators.
    """
    SEVERITY_CHOICES = [
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High'),
        ('Critical', 'Critical'),
    ]

    STATUS_CHOICES = [
        ('Open', 'Open'),
        ('Investigating', 'Investigating'),
        ('Resolved', 'Resolved'),
    ]

    SOURCE_CHOICES = [
        ('System', 'System'),
        ('Manual', 'Manual'),
    ]

    # Primary key utilizing UUIDs to align with enterprise design standards
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Text metadata
    title = models.CharField(max_length=255, help_text="A concise, system-generated incident title.")
    description = models.TextField(help_text="A high-level summary of the associated facility alerts.")
    ai_analysis = models.TextField(blank=True, default='', help_text="Deterministic mathematical explanation of the behavioral patterns.")
    
    # State flags
    severity_level = models.CharField(
        max_length=20, 
        choices=SEVERITY_CHOICES, 
        default='Medium'
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='Open'
    )
    source = models.CharField(
        max_length=20, 
        choices=SOURCE_CHOICES, 
        default='System'
    )

    # Many-to-Many connection with Alerts
    associated_alerts = models.ManyToManyField(
        'alerts.Alert',
        blank=True,
        related_name='incidents',
        help_text="Underlying alert payloads encapsulated within this incident case file."
    )

    # Lifecycle Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        """
        Model lifecycle override.
        Automatically manages the 'resolved_at' timestamp status workflow.
        """
        if self.status == 'Resolved':
            if not self.resolved_at:
                self.resolved_at = timezone.now()
        else:
            self.resolved_at = None
            
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Incident: {self.title} - [{self.severity_level}] [{self.status}]"
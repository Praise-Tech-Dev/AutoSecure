"""
Incident Analysis Engine Service (backend/incidents/services/incident_analyzer.py)
Author: Group 30 (Senior Architect & Technical Supervisor)
Date: June 2026

Implements the deterministic rules engine that clusters security alerts,
evaluates risk severity scales, and structures AI explainability summaries.
"""

import datetime
from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from typing import List, Tuple

from alerts.models import Alert
from incidents.models import Incident


class IncidentAnalysisEngine:
    """
    Pure-service core containing operational business logic.
    Decoupled from views to ensure clean modular testing.
    """

    @classmethod
    @transaction.atomic
    def process_new_alert(cls, alert: Alert) -> Incident:
        """
        Analyzes a newly created Alert, matches it against recent alerts from
        the same camera/location to group them, and structures the Incident.
        """
        # Temporal clustering window limit: 5 Minutes lookback
        lookback_window = timezone.now() - datetime.timedelta(minutes=5)

        # Look for open incidents on the same camera created within the time window
        # Matches both exact camera foreign keys and legacy camera indicators
        existing_incident = Incident.objects.filter(
            source='System',
            status='Open',
            created_at__gte=lookback_window
        ).filter(
            Q(associated_alerts__camera=alert.camera) |
            Q(associated_alerts__camera_name=alert.camera_name)
        ).distinct().first()

        if existing_incident:
            # Group this alert into the existing spatial-temporal incident container
            existing_incident.associated_alerts.add(alert)
            return cls._re_evaluate_incident(existing_incident)
        else:
            # Create a brand new incident container
            return cls._create_new_incident(alert)

    @classmethod
    def _create_new_incident(cls, alert: Alert) -> Incident:
        """Initializes a new incident and evaluates its initial rules."""
        title, description, severity, analysis = cls._evaluate_rules([alert])
        
        incident = Incident.objects.create(
            title=title,
            description=description,
            severity_level=severity,
            ai_analysis=analysis,
            status='Open',
            source='System'
        )
        incident.associated_alerts.add(alert)
        return incident

    @classmethod
    def _re_evaluate_incident(cls, incident: Incident) -> Incident:
        """Re-evaluates an existing incident when new alerts are added."""
        alerts = list(incident.associated_alerts.all())
        title, description, severity, analysis = cls._evaluate_rules(alerts)
        
        incident.title = title
        incident.description = description
        incident.severity_level = severity
        incident.ai_analysis = analysis
        incident.save()
        return incident

    @classmethod
    def _evaluate_rules(cls, alerts: List[Alert]) -> Tuple[str, str, str, str]:
        """
        Applies deterministic rules to classify the incident.
        Returns: (Title, Description, Severity, AI_Analysis)
        """
        # Extract unique types and categories from alerts list
        alert_types = {a.alert_type for a in alerts}
        classes = {a.actor_class for a in alerts if a.actor_class}
        locations = {a.camera_name for a in alerts if a.camera_name}
        
        camera_name = list(locations)[0] if locations else "Facility Workstation"

        # Check for matching rules
        is_theft = any("removal" in t.lower() or "theft" in t.lower() for t in alert_types)
        has_person = any("person" in c.lower() or "loiter" in t.lower() for c in classes for t in alert_types)
        is_restricted = any("restricted" in t.lower() or "boundary" in t.lower() for t in alert_types)
        is_after_hours = any("hours" in t.lower() or "after" in t.lower() for t in alert_types)

        # Rule 1: Possible Theft Scenario (Object Removal + Person Presence)
        if is_theft and has_person:
            title = "Possible Asset Theft in Progress"
            description = f"An high-value asset was removed from its workstation at {camera_name} while a person was detected in close proximity."
            severity = "Critical"
            analysis = (
                f"A laptop or monitored equipment disappeared shortly after a person was detected near the workstation area "
                f"at {camera_name}. The asset has remained un-detected for the grace lookback period. "
                f"This behavioral pattern is highly consistent with an unauthorized, opportunistic removal event. "
                f"Immediate security dispatch to exit gate corridors is recommended."
            )
            return title, description, severity, analysis

        # Rule 2: Critical Intrusion Scenario (Restricted Area + After-Hours)
        if is_restricted and is_after_hours:
            title = "Critical Restricted Zone Breach After-Hours"
            description = f"An unauthorized individual entered a secured zone at {camera_name} during locked curfew hours."
            severity = "Critical"
            analysis = (
                f"The system detected a restricted zone boundary breach during scheduled lockup hours at {camera_name}. "
                f"The point-in-polygon (PIP) ray-casting check registered an active spatial intersection coordinates check. "
                f"This behavior points to a high-probability unauthorized ingress into physical server pods or instructor areas."
            )
            return title, description, severity, analysis

        # Rule 3: Single Object Removal Alert
        if is_theft:
            title = "Suspicious Asset Disappearance"
            description = f"A monitored target asset is no longer detected at {camera_name}."
            severity = "High"
            analysis = (
                f"A primary protected asset (class: laptop/monitor) was suddenly lost from the camera viewport. "
                f"No matching classification is found in the current frame, indicating that the item was either completely "
                f"obscured or removed from the workspace. Investigating officers should verify asset ownership."
            )
            return title, description, severity, analysis

        # Rule 4: Single Boundary Breach Alert
        if is_restricted:
            title = "Restricted Boundary Intrusion"
            description = f"A person has breached a designated security polygon boundary at {camera_name}."
            severity = "High"
            analysis = (
                f"The Point-In-Polygon (PIP) ray-casting algorithm registered an active centroid intersection with "
                f"the restricted boundaries configured for {camera_name}. An operator should review live footage "
                f"to verify if the individual is authorized staff or an intruder."
            )
            return title, description, severity, analysis

        # Rule 5: Suspicious Loitering Alert
        if any("loiter" in t.lower() for t in alert_types):
            title = "Suspicious Loitering Warning"
            description = f"An individual has remained stationary in an monitored workstation zone at {camera_name}."
            severity = "Medium"
            analysis = (
                f"The tracking duration for an active person track has exceeded the configured loitering limits at {camera_name}. "
                f"The individual is stationary near workstations with no active learning transaction logged, suggesting "
                f"potential preparatory observation before an asset theft attempt."
            )
            return title, description, severity, analysis

        # Rule 6: After-Hours Presence Alert
        if is_after_hours:
            title = "After-Hours Presence warning"
            description = f"An individual was detected inside the facility at {camera_name} during lockup curfew."
            severity = "High"
            analysis = (
                f"An active track was registered at {camera_name} during restricted facility operating hours. "
                f"An immediate verification of authorization permissions is required to determine if this is "
                f"an approved system administrator or an illegal trespasser."
            )
            return title, description, severity, analysis

        # Rule 7: General Cumulative Correlation (Multiple unrelated alarms in short period)
        if len(alerts) > 1:
            title = "Multiple Correlated Security Alarms"
            description = f"The system compiled {len(alerts)} distinct alerts at {camera_name} within a short time window."
            severity = "High"
            analysis = (
                f"The system has combined several sequential alerts at {camera_name} to prevent operator alert fatigue. "
                f"Correlated alerts include: {', '.join(alert_types)}. Please inspect all associated telemetry logs."
            )
            return title, description, severity, analysis

        # Fallback Default Case
        first_alert = alerts[0]
        return (
            f"Active Alert: {first_alert.alert_type}",
            f"Security alert triggered on {camera_name}.",
            "Medium",
            f"The system logged an alert for {first_alert.alert_type} with confidence {first_alert.confidence_at_trigger * 100:.1f}%. Awaiting operator on-site review."
        )
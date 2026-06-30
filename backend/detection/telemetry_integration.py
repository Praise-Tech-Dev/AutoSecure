"""
Integration template for run_perception.py — telemetry & screenshot capture.

This module demonstrates how to integrate DetectionLog and AlertScreenshot
into your computer vision loop for high-frequency logging and alert explainability.

Usage:
  Import this module in run_perception.py and call the logging functions
  during your object tracking and alert generation loops.
"""

import json
import os
import cv2
from datetime import datetime
from typing import Optional, Set

# Django ORM imports (ensure Django is setup before using)
from alerts.models import DetectionLog, AlertScreenshot, Alert, Camera


def log_detection_frame(
    camera,
    tracked_objects: dict,
    session_key: Optional[str] = None,
    seen_object_ids: Optional[Set[int]] = None,
) -> None:
    """
    Log tracked objects to DetectionLog without duplicating the same object
    within the same processing session.

    Args:
        camera: Camera instance associated with the stream/video.
        tracked_objects: Dict mapping object_id → {bbox, class, confidence, ...}
        session_key: Optional identifier for the current processing session/video.
        seen_object_ids: Optional set used to remember objects already logged.
    """
    if seen_object_ids is None:
        seen_object_ids = set()

    for obj_id, obj_info in tracked_objects.items():
        bbox = obj_info.get("bbox", [])  # [x_min, y_min, x_max, y_max]
        class_label = obj_info.get("class", "unknown")
        confidence = obj_info.get("confidence", 0.0)

        # Always emit a log trace for the tracked object, but only persist
        # the first occurrence of the object within the same session.
        should_persist = not (session_key and obj_id in seen_object_ids)

        if should_persist:
            DetectionLog.objects.create(
                camera=camera,
                object_class=class_label,
                confidence=float(confidence),
                bbox_coordinates=json.dumps(bbox)
            )
            if session_key:
                seen_object_ids.add(obj_id)

        print(f"[DetectionLog] {class_label} @ {camera.name} (conf={confidence:.2f})")


def capture_alert_screenshot(
    alert_id: str,
    frame,
    output_dir: str = "media/screenshots/"
) -> str:
    """
    Capture and save a screenshot when an alert is triggered.
    Stores path reference in AlertScreenshot model (FR-6.1).
    
    Args:
        alert_id: UUID of the Alert object that was just created
        frame: OpenCV image frame (numpy array)
        output_dir: Directory to save screenshots (created if missing)
    
    Returns:
        Saved file path for logging/reference
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Use alert UUID in filename for uniqueness
    screenshot_filename = f"{alert_id}.jpg"
    screenshot_path = os.path.join(output_dir, screenshot_filename)
    
    # Write frame to disk
    success = cv2.imwrite(screenshot_path, frame)
    if not success:
        print(f"[ERROR] Failed to write screenshot: {screenshot_path}")
        return ""
    
    # Record in database
    try:
        alert = Alert.objects.get(id=alert_id)
        AlertScreenshot.objects.create(
            alert=alert,
            image_path=screenshot_path
        )
        print(f"[AlertScreenshot] Saved: {screenshot_path}")
    except Alert.DoesNotExist:
        print(f"[ERROR] Alert {alert_id} not found in database")
        return ""
    
    return screenshot_path


# ============================================================================
# INTEGRATION EXAMPLE for run_perception.py
# ============================================================================
#
# In your run_perception.py main loop, add these calls:
#
# 1. Inside your object tracking loop (high-frequency):
#    log_detection_frame(camera_id=1, tracked_objects=tracked_objects)
#
# 2. When a new alert is generated and saved to database:
#    new_alert = Alert.objects.create(
#        camera=active_camera,
#        alert_type="loitering",
#        confidence_at_trigger=0.95,
#        actor_class="person",
#        bbox_trigger=json.dumps([100, 200, 300, 400]),
#        status="New"
#    )
#    capture_alert_screenshot(str(new_alert.id), frame)
#
# ============================================================================

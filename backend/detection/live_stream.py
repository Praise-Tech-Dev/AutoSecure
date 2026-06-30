import cv2
import time

from detection.frame_buffer import latest_frames, frame_lock


def generate_live_stream(camera):

    while True:

        with frame_lock:
            frame = latest_frames.get(camera.id)

        if frame is None:
            time.sleep(0.05)
            continue

        _, buffer = cv2.imencode(".jpg", frame)

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + buffer.tobytes()
            + b"\r\n"
        )

import cv2
import json
import os
import time


from alerts.models import (
    Camera,
    Alert,
)

from detection.tracker import StatefulTracker
from detection.rules import SecurityRuleEngine

from detection.telemetry_integration import (
    log_detection_frame,
    capture_alert_screenshot,
)

from asgiref.sync import async_to_sync

from channels.layers import get_channel_layer

channel_layer = get_channel_layer()

_detector = None

def get_detector():
    global _detector

    if _detector is None:
        from detection.yolo_detector import YOLODetector

        _detector = YOLODetector(
            model_weight="yolov8n.pt",
            conf_threshold=0.45,
        )

    return _detector


def generate_live_stream(camera):
    
    detector = get_detector()

    tracker = StatefulTracker()
    rules_engine = SecurityRuleEngine()

    source = camera.stream_source
    # to remove later
    print("Current working directory:", os.getcwd())
    print("Configured source:", source)
    print("Absolute source:", os.path.abspath(source))
    if source.isdigit():
        source = int(source)
    else:
        source = os.path.abspath(source)

    print(source)

    cap = cv2.VideoCapture(source)

    if not cap.isOpened():
        raise Exception("Cannot open camera stream.")
    
    seen_object_ids = set()
    session_key = f"live-{camera.id}"

    frame_count = 0

    tracked_objects = {}
    active_alerts = {}

    while True:

        if frame_count % 30 == 0:
            camera.refresh_from_db()

        if not camera.is_active:
            break
        
        ret, frame = cap.read()

        if not ret:
            break
        
        frame_count += 1
        frame = cv2.resize(frame, (640, 480))

        

        

        if frame_count == 1 or frame_count % 10 == 0:
            detections = detector.detect_frame(frame)

            tracked_objects = tracker.update(detections)

            
        
        

        if frame_count % 20 == 0:
            log_detection_frame(
                camera,
                tracked_objects,
                session_key=session_key,
                seen_object_ids=seen_object_ids,
            )

        for obj_id, obj_info in tracked_objects.items():

            bbox = obj_info["bbox"]
            class_name = obj_info["class"]
            confidence = obj_info["confidence"]

            x1, y1, x2, y2 = bbox

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2,
            )

            cv2.putText(
                frame,
                f"ID:{obj_id} {class_name} {confidence:.2f}",
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2,
            )

        loiter_alerts = rules_engine.check_loitering(
            tracked_objects,
            time_threshold_sec=8,
        )

        after_hours_alerts = rules_engine.check_after_hours(
            tracked_objects,
            start_hour=22,
            end_hour=6,
        )

        theft_alerts = rules_engine.check_object_removal(
            tracked_objects,
            disappearance_grace_period_sec=3,
        )

        all_alerts = (
            loiter_alerts
            + after_hours_alerts
            + theft_alerts
        )


        y = 40

        for alert in all_alerts:

            actor_class = "person"

            description = alert.get("description", "").lower()

            if "laptop" in description:
                actor_class = "laptop"
            elif "backpack" in description:
                actor_class = "backpack"
            elif "monitor" in description:
                actor_class = "monitor"
            elif "cell phone" in description:
                actor_class = "cell phone"

            alert_key = (
                alert["type"],
                actor_class,
            )

            current_time = time.time()

            if (
                alert_key not in active_alerts
                or current_time - active_alerts[alert_key] > 30
            ):

                db_alert = Alert.objects.create(
                    camera=camera,
                    camera_name=camera.name,
                    alert_type=alert["type"],
                    confidence_at_trigger=alert["confidence"],
                    status="New",
                    actor_class=actor_class,
                    bbox_trigger=json.dumps(alert["bbox"]),
                )

                async_to_sync(channel_layer.group_send)(
                    "alerts",
                    {
                        "type": "alert_message",
                        "data": {
                            "event": "NEW_ALERT",
                            "data": {
                                "id": str(db_alert.id),
                                "camera_name": db_alert.camera_name,
                                "alert_type": db_alert.alert_type,
                                "status": db_alert.status,
                                "actor_class": db_alert.actor_class,
                                "confidence": db_alert.confidence_at_trigger,
                                "timestamp": current_time,
                            },
                        },
                    },
                )

                capture_alert_screenshot(
                    str(db_alert.id),
                    frame,
                )

                active_alerts[alert_key] = current_time

            severity = alert.get(
                "severity",
                "INFO",
            )

            cv2.putText(
                frame,
                f"{severity} - {alert['type']}",
                (20,y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0,0,255),
                2,
            )
        

            y += 30

        _, buffer = cv2.imencode(
            ".jpg",
            frame,
            [cv2.IMWRITE_JPEG_QUALITY, 70],
        )

        frame_bytes = buffer.tobytes()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + frame_bytes
            + b"\r\n"
        )
    
    cap.release()
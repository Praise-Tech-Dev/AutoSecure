import cv2
import json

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


_detector = None

def get_detector():
    global _detector

    if _detector is None:
        from detection.yolo_detector import YOLODetector

        _detector = YOLODetector(
            model_weight="yolov8s.pt",
            conf_threshold=0.45,
        )

    return _detector


def generate_live_stream(camera):
    detector = get_detector()

    tracker = StatefulTracker()
    rules_engine = SecurityRuleEngine()

    source = camera.stream_source

    if source.isdigit():
        source = int(source)

    cap = cv2.VideoCapture(source)

    if not cap.isOpened():
        raise Exception("Cannot open camera stream.")
    
    while True:

        camera.refresh_from_db()

        if not camera.is_active:
            break
        
        ret, frame = cap.read()

        if not ret:
            break

        detections = detector.detect_frame(frame)

        tracked_objects = tracker.update(detections)

        log_detection_frame(
            camera,
            tracked_objects,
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

            description = alert["description"].lower()

            if "laptop" in description:
                actor_class = "laptop"
            elif "backpack" in description:
                actor_class = "backpack"
            elif "monitor" in description:
                actor_class = "monitor"
            elif "cell phone" in description:
                actor_class = "cell phone"

            exists = Alert.objects.filter(
                alert_type=alert["type"],
                status="New",
                actor_class=actor_class,
            ).exists()

            if not exists:

                db_alert = Alert.objects.create(
                    camera=camera,
                    camera_name=camera.name,
                    alert_type=alert["type"],
                    confidence_at_trigger=alert["confidence"],
                    status="New",
                    actor_class=actor_class,
                    bbox_trigger=json.dumps(alert["bbox"]),
                )

                capture_alert_screenshot(
                    str(db_alert.id),
                    frame,
                )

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
        )

        frame_bytes = buffer.tobytes()

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + frame_bytes
            + b"\r\n"
        )

    cap.release()
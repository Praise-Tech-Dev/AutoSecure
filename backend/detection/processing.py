import cv2
import time
import json
import os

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
from incidents.services.incident_analyser import IncidentAnalysisEngine

def process_uploaded_video(video_path):
    from detection.yolo_detector import YOLODetector

    detector = YOLODetector(
    model_weight="yolov8n.pt",
    conf_threshold=0.45
)

    tracker = StatefulTracker()
    rules_engine = SecurityRuleEngine()

    camera = Camera.objects.first()

    # if camera:
    #     log_detection_frame(camera, tracked_objects)
        
    cap = cv2.VideoCapture(video_path)


    if not cap.isOpened():
        raise Exception("Cannot open uploaded video")

    output_dir = "media/processed_videos"
    os.makedirs(output_dir, exist_ok=True)

    output_filename = (
        os.path.splitext(os.path.basename(video_path))[0]
        + "_processed.mp4"
    )

    output_path = os.path.join(
        output_dir,
        output_filename,
    )

    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 30

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")

    writer = cv2.VideoWriter(
        output_path,
        fourcc,
        fps,
        (frame_width, frame_height),
    )

    frame_count = 0
    total_detections = 0
    start = time.time()
    print(f"Processing uploaded video: {os.path.basename(video_path)}")

    alert_count = 0
    seen_object_ids = set()
    session_key = os.path.splitext(os.path.basename(video_path))[0]

    while True:
        ret, frame = cap.read()

        if not ret:
            break

        frame_count += 1
        if frame_count % 100 == 0:
            print(f"Processing frame {frame_count}")
            
        detections = detector.detect_frame(frame)
        total_detections += len(detections)

        tracked_objects = tracker.update(detections)
        
        if camera:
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

            description = alert["description"].lower()

            if "laptop" in description:
                actor_class = "laptop"
            elif "backpack" in description:
                actor_class = "backpack"
            elif "monitor" in description:
                actor_class = "monitor"
            elif "cell phone" in description:
                actor_class = "cell phone"

            alert_exists = Alert.objects.filter(
                alert_type=alert["type"],
                status="New",
                actor_class=actor_class,
            ).exists()

            if not alert_exists:
                
                db_alert = Alert.objects.create(
                    camera=camera,
                    camera_name=camera.name if camera else "Uploaded Video",
                    alert_type=alert["type"],
                    confidence_at_trigger=alert["confidence"],
                    status="New",
                    actor_class=actor_class,
                    bbox_trigger=json.dumps(alert["bbox"]),
                )

                try:
                    IncidentAnalysisEngine.process_new_alert(db_alert)
                except Exception as incident_error:
                    print(f"Incident creation failed for alert {db_alert.id}: {incident_error}")

                capture_alert_screenshot(
                    str(db_alert.id),
                    frame,
                )
            
                alert_count += 1

            severity = alert.get("severity", "INFO")

            cv2.putText(
                frame,
                f"{severity} - {alert['type']}",
                (20, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 255),
                2,
            )

            y += 30


        writer.write(frame)

        
    cap.release()
    writer.release()

    print(f"Processed video saved to: {output_path}")

    return {
    "frames_processed": frame_count,
    "detections_found": total_detections,
    "alerts_created": alert_count,
    "processing_time": round(time.time() - start, 2),
    "processed_video": output_path,
    }
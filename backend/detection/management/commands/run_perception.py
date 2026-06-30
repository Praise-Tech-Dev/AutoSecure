"""
Django Custom Management Command - run_perception (Modular Ingestion Core)

Coordinates real-time frame ingestion, feeds video streams through the YOLOv8 
detector, tracks object paths, processes mathematical security rules, and 
persists any newly encountered security threat alerts cleanly into your 
modular Alerts SQLite database table.
"""

import cv2
import time
import sys
import json
import numpy as np
from django.core.management.base import BaseCommand

# Import Core Ingestive & Tracking Modules
from detection.yolo_detector import YOLODetector
from detection.tracker import StatefulTracker
from detection.video_processor import ThreadedVideoProcessor
from detection.rules import SecurityRuleEngine
from incidents.services.incident_analyser import IncidentAnalysisEngine


class Command(BaseCommand):
    help = "Launches the Phase 1 + Phase 2 integrated computer vision perception and rule engine security loop with Phase 3 SQLite persistence."

    def add_arguments(self, parser):
        parser.add_argument(
            '--source',
            type=str,
            default='0',
            help='Source for feed ingestion. Use "0" for webcam or write path to your test video.'
        )
        parser.add_argument(
            '--model',
            type=str,
            default='yolov8n.pt',
            help='YOLO Weight selection. Change to "yolov8n.pt" or "yolov8m.pt" for improved accuracy.'
        )

    def handle(self, *args, **options):
        # Importing inside the handle method prevents circular dependencies 
        # during Django's initial startup registration check!
        from alerts.models import Alert, Camera

        source_arg = options['source']
        model_arg = options['model']
        
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(self.style.SUCCESS("  DJANGO PORTAL: ACTIVE MODULE INGESTION PROCESS (PHASE 3 DB)"))
        self.stdout.write(self.style.SUCCESS("=" * 70))

        # Handle webcam vs video source
        try:
            source = int(source_arg)
            source_name = f"Webcam Index {source}"
        except ValueError:
            source = source_arg
            source_name = f"Footage File Source: {source}"

        # Initialize core components
        try:
            detector = YOLODetector(model_weight=model_arg, conf_threshold=0.45)
            tracker = StatefulTracker()
            processor = ThreadedVideoProcessor(source_path=source)
            rules_engine = SecurityRuleEngine()
            processor.start()
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"[FATAL SETUP ERROR]: {e}"))
            sys.exit(1)

        # ------------------------------------------------------------------
        # DYNAMIC ENVIRONMENT RESOLUTION (Isolating the Restricted Zone)
        # ------------------------------------------------------------------
        source_str_lower = str(source).lower()

        # 1. Check if the active video is your "Big Gate" restricted access dataset
        if any(keyword in source_str_lower for keyword in ["gate", "unauthorized", "intrusion", "breach", "restricted"]):
            self.stdout.write(self.style.WARNING("[!] Dynamic Rules Engine: 'Big Gate' Video Detected. Initializing Gate coordinates..."))
            restricted_zone = [
                (180, 100),   # Top-Left of gate
                (460, 100),   # Top-Right of gate
                (460, 460),   # Bottom-Right of gate
                (180, 460)    # Bottom-Left of gate
            ]
            zone_label = "SECURE GATE ENTRANCE ZONE"
            enable_restricted_rule = True

        # 2. Check if the active video is your standard computer laboratory workspace video
        elif any(keyword in source_str_lower for keyword in ["laboratory", "lab"]):
            self.stdout.write(self.style.SUCCESS("[*] Dynamic Rules Engine: Lab Workspace Detected. Initializing classroom coordinates..."))
            restricted_zone = [
                (320, 50),   # Top-Left whiteboard podium
                (600, 50),   # Top-Right
                (600, 300),  # Bottom-Right
                (320, 300)   # Bottom-Left
            ]
            zone_label = "LAB WHITEBOARD ZONE"
            enable_restricted_rule = True

        # 3. Disable restricted zone checking entirely for other videos (such as pure desk theft videos)
        else:
            self.stdout.write(self.style.NOTICE("[*] Dynamic Rules Engine: General Desk Workspace Detected. Deactivating restricted zone overlay."))
            restricted_zone = []
            zone_label = ""
            enable_restricted_rule = False


        # Configure OpenCV resizable visual GUI window
        window_title = "University Facility Security System - Active Surveillance Engine"
        cv2.namedWindow(window_title, cv2.WINDOW_NORMAL)

        start_time = time.time()
        frame_counter = 0
        fps = 0.0

        try:
            while processor.is_running:
                frame = processor.read_frame()
                if frame is None:
                    time.sleep(0.01)
                    continue

                # Step 1: Run Object Detection Inference
                detections = detector.detect_frame(frame)
                
                # Step 2: Run Class-Aware Centroid Tracking
                tracked_objects = tracker.update(detections)

                # Step 3: Run Deterministic Security Rules Engine
                loiter_alerts = rules_engine.check_loitering(tracked_objects, time_threshold_sec=8.0)
                # Conditionally run restricted zone calculations based on active dataset parameters
                if enable_restricted_rule and len(restricted_zone) > 0:
                    zone_alerts = rules_engine.check_restricted_entry(tracked_objects, restricted_polygon=restricted_zone)
                else:
                    zone_alerts = []
                after_hours_alerts = rules_engine.check_after_hours(tracked_objects, start_hour=22, end_hour=6)
                theft_alerts = rules_engine.check_object_removal(tracked_objects, disappearance_grace_period_sec=3.0)

                # Step 4: Consolidate active threats and save unique alerts to SQLite Database
                all_active_alerts = loiter_alerts + zone_alerts + after_hours_alerts + theft_alerts
                for alert in all_active_alerts:
                    # Map description/type to actor class safely
                    actor_class = "person"
                    desc_lower = alert["description"].lower()
                    if "laptop" in desc_lower:
                        actor_class = "laptop"
                    elif "backpack" in desc_lower:
                        actor_class = "backpack"
                    elif "monitor" in desc_lower:
                        actor_class = "monitor"
                    elif "cell phone" in desc_lower:
                        actor_class = "cell phone"

                    # Database Write Guard: Prevent logging duplicate lines for the exact same active warning
                    alert_exists = Alert.objects.filter(
                        alert_type=alert["type"],
                        status="New",
                        notes=""
                    ).exists()

                    if not alert_exists:
                        try:
                            default_camera = Camera.objects.first()
                            new_db_alert = Alert.objects.create(
                                camera=default_camera,
                                camera_name=(default_camera.name if default_camera else 'Unknown Camera'),
                                alert_type=alert["type"],
                                confidence_at_trigger=alert["confidence"],
                                status="New",
                                actor_class=actor_class,
                                bbox_trigger=json.dumps(alert["bbox"])
                            )

                            try:
                                incident = IncidentAnalysisEngine.process_new_alert(new_db_alert)
                                self.stdout.write(self.style.SUCCESS(
                                    f"💾 [DATABASE COMMITTED]: Saved {alert['type']} to Alerts Table and linked to incident {incident.id}"
                                ))
                            except Exception as incident_err:
                                self.stdout.write(self.style.ERROR(f"[INCIDENT CREATION FAILED]: {incident_err}"))
                        except Exception as db_err:
                            self.stdout.write(self.style.ERROR(f"[DB WRITE FAILED]: {db_err}"))

                    # Always print notice alert trace output to terminal
                    self.stdout.write(self.style.NOTICE(
                        f"⚠️  [{alert['type']}] (Severity: {alert['severity']}) - {alert['description']}"
                    ))

                # Visual Rendering: Transparent red Restricted Area boundaries (Only if rule is active!)
                if enable_restricted_rule and len(restricted_zone) > 0:
                    pts = np.array(restricted_zone, np.int32).reshape((-1, 1, 2))
                    overlay = frame.copy()
                    cv2.fillPoly(overlay, [pts], (0, 0, 255))
                    cv2.addWeighted(overlay, 0.15, frame, 0.85, 0, frame) # Merges overlay smoothly
                    cv2.polylines(frame, [pts], isClosed=True, color=(0, 0, 255), thickness=2)
                    cv2.putText(frame, zone_label, (restricted_zone[0][0] + 5, restricted_zone[0][1] - 8),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 2)

                # Visual Rendering: Dynamic tracked targets & bounding boxes
                rendered_count = 0
                for obj_id, obj_info in tracked_objects.items():
                    if not tracker.is_visible(obj_id, threshold_seconds=0.4):
                        continue

                    bbox = obj_info["bbox"]
                    class_label = obj_info["class"]
                    confidence = obj_info["confidence"]
                    time_tracked = int(obj_info.get("duration", 0.0))

                    # Map standard aesthetic boundary colors
                    color_map = {"person": (0, 0, 255), "monitor": (255, 0, 255), "laptop": (255, 0, 0), "backpack": (0, 255, 0)}
                    color = color_map.get(class_label, (255, 255, 255))

                    cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
                    label_text = f"ID:{obj_id} {class_label} ({confidence * 100:.1f}%) [{time_tracked}s]"
                    cv2.putText(frame, label_text, (bbox[0], bbox[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.42, color, 2)
                    cv2.circle(frame, obj_info["centroid"], 4, (0, 255, 0), -1)
                    rendered_count += 1

                # Calculate execution telemetry FPS metrics
                frame_counter += 1
                if frame_counter % 15 == 0:
                    fps = frame_counter / (time.time() - start_time)

                cv2.putText(frame, f"FPS: {fps:.1f}", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(frame, f"Active Assets: {rendered_count}", (15, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                if all_active_alerts:
                    cv2.putText(frame, "!!! SECURITY ALERT BREACH !!!", (15, 340), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

                # Render active visual frame
                cv2.imshow(window_title, frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        except KeyboardInterrupt:
            pass
        finally:
            # Gracefully release system hardware resources and threads
            processor.stop()
            cv2.destroyAllWindows()
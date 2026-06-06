import cv2
import time
import sys
import numpy as np
from django.core.management.base import BaseCommand
from detection.yolo_detector import YOLODetector
from detection.tracker import StatefulTracker
from detection.video_processor import ThreadedVideoProcessor
from detection.rules import SecurityRuleEngine

class Command(BaseCommand):
    help = "Launches the Phase 1 + Phase 2 integrated computer vision perception and rule engine security loop."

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
            default='yolov8s.pt',
            help='YOLO Weight selection. Change to "yolov8s.pt" or "yolov8m.pt" for improved accuracy.'
        )

    def handle(self, *args, **options):
        source_arg = options['source']
        model_arg = options['model']
        
        self.stdout.write(self.style.SUCCESS("=" * 70))
        self.stdout.write(self.style.SUCCESS("  DJANGO SOC DIAGNOSTIC: CONFIGURING RULES ENGINE (PHASE 2)"))
        self.stdout.write(self.style.SUCCESS("=" * 70))

        try:
            source = int(source_arg)
            source_name = f"Webcam Index {source}"
        except ValueError:
            source = source_arg
            source_name = f"Video File: {source}"

        try:
            detector = YOLODetector(model_weight=model_arg, conf_threshold=0.45)
            tracker = StatefulTracker()
            processor = ThreadedVideoProcessor(source_path=source)
            rules_engine = SecurityRuleEngine()
            processor.start()
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"[FATAL SETUP ERROR]: {e}"))
            sys.exit(1)

        # Draw a custom polygon matching the front instructor space in your lab clip
        restricted_zone = [
            (320, 50),   # Top-Left corner near whiteboard
            (600, 50),   # Top-Right corner near window
            (600, 300),  # Bottom-Right boundary edge
            (320, 300)   # Bottom-Left boundary edge
        ]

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

                # Run CV Core layers
                detections = detector.detect_frame(frame)
                tracked_objects = tracker.update(detections)

                # Process Analytics Rules
                loiter_alerts = rules_engine.check_loitering(tracked_objects, time_threshold_sec=8.0)
                zone_alerts = rules_engine.check_restricted_entry(tracked_objects, restricted_polygon=restricted_zone)
                after_hours_alerts = rules_engine.check_after_hours(tracked_objects, start_hour=22, end_hour=6)
                theft_alerts = rules_engine.check_object_removal(tracked_objects, disappearance_grace_period_sec=3.0)

                # Consolidate alerts and pipe alerts to standard out
                all_active_alerts = loiter_alerts + zone_alerts + after_hours_alerts + theft_alerts
                for alert in all_active_alerts:
                    self.stdout.write(self.style.NOTICE(
                        f"⚠️  [{alert['type']}] (Severity: {alert['severity']}) - {alert['description']}"
                    ))

                # Visual Layer: Render Restricted Area Transparent Boundary Fill
                pts = np.array(restricted_zone, np.int32).reshape((-1, 1, 2))
                overlay = frame.copy()
                cv2.fillPoly(overlay, [pts], (0, 0, 255))
                cv2.addWeighted(overlay, 0.15, frame, 0.85, 0, frame)
                cv2.polylines(frame, [pts], isClosed=True, color=(0, 0, 255), thickness=2)
                cv2.putText(frame, "RESTRICTED POD ZONE", (restricted_zone[0][0] + 5, restricted_zone[0][1] - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 2)

                # Render active object paths
                rendered_count = 0
                for obj_id, obj_info in tracked_objects.items():
                    if not tracker.is_visible(obj_id, threshold_seconds=0.4):
                        continue

                    bbox = obj_info["bbox"]
                    class_label = obj_info["class"]
                    confidence = obj_info["confidence"]
                    time_tracked = int(obj_info.get("duration", 0.0))

                    color_map = {"person": (0, 0, 255), "monitor": (255, 0, 255), "laptop": (255, 0, 0), "backpack": (0, 255, 0)}
                    color = color_map.get(class_label, (255, 255, 255))

                    cv2.rectangle(frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, 2)
                    label_text = f"ID:{obj_id} {class_label} ({confidence * 100:.1f}%) [{time_tracked}s]"
                    cv2.putText(frame, label_text, (bbox[0], bbox[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.42, color, 2)
                    cv2.circle(frame, obj_info["centroid"], 4, (0, 255, 0), -1)
                    rendered_count += 1

                frame_counter += 1
                if frame_counter % 15 == 0:
                    fps = frame_counter / (time.time() - start_time)

                cv2.putText(frame, f"FPS: {fps:.1f}", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                cv2.putText(frame, f"Active Assets: {rendered_count}", (15, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                if all_active_alerts:
                    cv2.putText(frame, "!!! SECURITY ALERT BREACH !!!", (15, 340), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

                cv2.imshow(window_title, frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        except KeyboardInterrupt:
            pass
        finally:
            processor.stop()
            cv2.destroyAllWindows()
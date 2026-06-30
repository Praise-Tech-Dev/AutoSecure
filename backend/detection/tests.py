from django.test import TestCase

from alerts.models import Camera, DetectionLog
from detection.telemetry_integration import log_detection_frame


class TelemetryIntegrationTests(TestCase):
    def test_log_detection_frame_dedupes_objects_within_session(self):
        camera = Camera.objects.create(name="Test Camera", stream_source="0")
        tracked_objects = {
            1: {"bbox": [1, 2, 3, 4], "class": "person", "confidence": 0.91},
            2: {"bbox": [5, 6, 7, 8], "class": "laptop", "confidence": 0.84},
        }

        seen_object_ids = set()

        log_detection_frame(
            camera,
            tracked_objects,
            session_key="video-1",
            seen_object_ids=seen_object_ids,
        )
        log_detection_frame(
            camera,
            tracked_objects,
            session_key="video-1",
            seen_object_ids=seen_object_ids,
        )

        self.assertEqual(DetectionLog.objects.count(), 2)
        self.assertEqual(
            set(DetectionLog.objects.values_list("object_class", flat=True)),
            {"person", "laptop"},
        )

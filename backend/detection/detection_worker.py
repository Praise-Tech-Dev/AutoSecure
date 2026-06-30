# detection/detection_worker.py

class DetectionWorker(threading.Thread):

    def __init__(self, camera):
        ...
        self.detector = get_detector()
        self.tracker = StatefulTracker()
        self.rules_engine = SecurityRuleEngine()

    def run(self):
        while self.running:

            frame = frame_buffer.read()

            if frame is None:
                continue

            self.process_detection(frame)

    def process_detection(self, frame):
        """
        MOVE ALL THE CODE FROM generate_live_stream()
        THAT DOES DETECTION INTO HERE.
        """

        detections = self.detector.detect_frame(frame)

        tracked_objects = self.tracker.update(detections)

        loiter_alerts = self.rules_engine.check_loitering(...)

        after_hours_alerts = ...

        theft_alerts = ...

        # Create alerts
        # Send websocket
        # Save screenshot
        # Draw bounding boxes

        frame_buffer.write(frame)
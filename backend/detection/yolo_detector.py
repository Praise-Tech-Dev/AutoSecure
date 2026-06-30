import os
import torch
from typing import List, Dict, Any
import numpy as np

os.environ["YOLO_VERBOSE"] = "False"

try:
    from ultralytics import YOLO
except ImportError:
    raise ImportError("Run: pip install ultralytics")


class YOLODetector:
    """
    YOLOv8 detector tuned for university security scenarios.

    Key design decisions:
    - Uses per-class confidence thresholds. Small/occluded objects like
      cell phones and backpacks need lower thresholds than large objects.
    - Defaults to yolov8s (small) instead of yolov8n (nano). The nano
      model trades too much accuracy for speed on objects like laptops
      and phones. Switch back to 'n' only if FPS becomes unacceptable.
    - Minimum bounding box area filter removes spurious tiny detections
      that pass the confidence gate but are too small to be real.
    """

    TARGET_CLASSES = {
        0:  "person",
        24: "backpack",
        26: "handbag",
        28: "suitcase",
        56: "chair",
        60: "desk",       # COCO 'dining table' — closest match for desks
        62: "monitor",    # COCO 'tv'
        63: "laptop",
        64: "mouse",
        66: "keyboard",
        67: "cell phone",
        73: "book",
    }

    # Per-class confidence thresholds.
    # Small/handheld objects need lower thresholds to surface at all;
    # large furniture can tolerate higher thresholds to avoid false positives.
    CLASS_THRESHOLDS: Dict[int, float] = {
        0:  0.50,   # person — medium: too low = ghost detections
        24: 0.35,   # backpack — often worn/occluded, needs sensitivity
        26: 0.35,   # handbag
        28: 0.40,   # suitcase
        56: 0.50,   # chair
        60: 0.50,   # desk/table
        62: 0.45,   # monitor
        63: 0.40,   # laptop — partially open lids confuse the model
        64: 0.35,   # mouse — tiny object
        66: 0.40,   # keyboard
        67: 0.30,   # cell phone — small, reflective, frequently mis-classified
        73: 0.40,   # book
    }

    # Minimum bounding box area in pixels (at 640x480).
    # Prevents spurious 2x2 pixel "detections" that pass low conf gates.
    MIN_BBOX_AREA: int = 400   # roughly 20x20 px

    def __init__(
        self,
        model_weight: str = "yolov8n.pt",   # 's' (small) not 'n' (nano)
        conf_threshold: float = 0.30,        # Global floor; per-class gates applied after
    ):
        self.global_conf_floor = conf_threshold

        if torch.cuda.is_available():
            self.device = "cuda"
        elif torch.backends.mps.is_available():
            self.device = "mps"
        else:
            self.device = "cpu"

        print(f"[YOLODetector] Loading: {model_weight}  |  Device: {self.device.upper()}")

        try:
            self.model = YOLO(model_weight)
            self.model.to(self.device)
        except Exception as e:
            print(f"[YOLODetector] Weight load failed ({e}), falling back to yolov8n.pt on CPU.")
            self.model = YOLO("yolov8n.pt")
            self.model.to("cpu")
            self.device = "cpu"

    def detect_frame(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Run inference on one frame and return filtered detections.

        Returns a list of dicts:
            class      : human-readable label
            class_id   : COCO integer class id
            confidence : float 0–1
            bbox       : [xmin, ymin, xmax, ymax] in pixels
        """
        if frame is None or frame.size == 0:
            return []

        results = self.model.predict(
            source=frame,
            conf=self.global_conf_floor,   # YOLO pre-filter; per-class gate applied below
            iou=0.40,                       # Slightly lower IoU = keep more distinct overlapping objects
            device=self.device,
            verbose=False,
            imgsz=640,
        )

        if not results:
            return []

        detections: List[Dict[str, Any]] = []
        boxes = results[0].boxes

        for box in boxes:
            class_id = int(box.cls[0].item())

            if class_id not in self.TARGET_CLASSES:
                continue

            confidence = float(box.conf[0].item())
            per_class_threshold = self.CLASS_THRESHOLDS.get(class_id, 0.45)

            # Apply per-class threshold gate
            if confidence < per_class_threshold:
                continue

            coords = box.xyxy[0].cpu().numpy().tolist()
            xmin, ymin, xmax, ymax = [int(c) for c in coords]

            # Drop bounding boxes that are unrealistically tiny
            area = (xmax - xmin) * (ymax - ymin)
            if area < self.MIN_BBOX_AREA:
                continue

            detections.append({
                "class":      self.TARGET_CLASSES[class_id],
                "class_id":   class_id,
                "confidence": round(confidence, 4),
                "bbox":       [xmin, ymin, xmax, ymax],
            })

        return detections

import time
import math
import numpy as np
from typing import Dict, List, Any, Tuple, Optional


class StatefulTracker:
    """
    Centroid-based object tracker with class-aware matching.

    Optimized for low-FPS environments:
    - Uses time-based disappearance tracking (seconds) instead of frame-based counters.
      This ensures that objects are cleaned up within the exact same real-world time 
      regardless of whether the system runs at 1.5 FPS or 60 FPS.
    - Added is_visible() helper so the rendering loop can hide bounding boxes
      immediately if they are not actively seen in the current frame, preventing
      ghost boxes from cluttering the screen.
    """

    # Maximum centroid displacement (pixels) before two detections are
    # considered different objects rather than the same one moving.
    DEFAULT_MAX_DISTANCE: float = 80.0

    CLASS_MAX_DISTANCE: Dict[str, float] = {
        "person":     120.0,   # People move quickly across the frame
        "backpack":    90.0,
        "handbag":     90.0,
        "suitcase":    80.0,
        "laptop":      60.0,   # Laptops rarely teleport; tight radius avoids cross-matching
        "cell phone":  50.0,
        "mouse":       50.0,
        "keyboard":    40.0,   # Essentially static
        "monitor":     40.0,
        "desk":        30.0,
        "chair":       60.0,
        "book":        40.0,
    }

    # Time-based threshold (in seconds) an object can be absent before being completely dropped.
    DEFAULT_MAX_DISAPPEARED_TIME: float = 1.5

    CLASS_MAX_DISAPPEARED_TIME: Dict[str, float] = {
        "person":     1.2,   # If a person is gone for 1.2s, drop them
        "laptop":     2.0,   # Allow longer occlusion grace for stationary hardware
        "backpack":   1.5,
        "cell phone": 1.0,   # Drop quickly if small handheld objects are lost
        "mouse":      1.0,
    }

    def __init__(self, default_max_disappeared_time: float = DEFAULT_MAX_DISAPPEARED_TIME):
        self.next_id = 0
        self.objects: Dict[int, Dict[str, Any]] = {}
        self.default_max_disappeared_time = default_max_disappeared_time

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _max_disappeared_time_for(self, class_name: str) -> float:
        return self.CLASS_MAX_DISAPPEARED_TIME.get(class_name, self.default_max_disappeared_time)

    def _max_distance_for(self, class_name: str) -> float:
        return self.CLASS_MAX_DISTANCE.get(class_name, self.DEFAULT_MAX_DISTANCE)

    @staticmethod
    def _centroid(bbox: List[int]) -> Tuple[int, int]:
        xmin, ymin, xmax, ymax = bbox
        return (int((xmin + xmax) / 2), int((ymin + ymax) / 2))

    @staticmethod
    def _distance(a: Tuple[int, int], b: Tuple[int, int]) -> float:
        return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)

    # ------------------------------------------------------------------
    # Registration / deregistration
    # ------------------------------------------------------------------

    def _register(
        self,
        centroid: Tuple[int, int],
        bbox: List[int],
        class_name: str,
        confidence: float,
    ) -> None:
        now = time.time()
        self.objects[self.next_id] = {
            "centroid":   centroid,
            "bbox":       bbox,
            "class":      class_name,
            "confidence": confidence,
            "first_seen": now,
            "last_seen":  now,
            "duration":   0.0,      # Seconds this object has been tracked
        }
        self.next_id += 1

    def _deregister(self, object_id: int) -> None:
        self.objects.pop(object_id, None)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update(self, detected_boxes: List[Dict[str, Any]]) -> Dict[int, Dict[str, Any]]:
        """
        Match incoming detections to existing tracks using time-based limits.
        """
        now = time.time()

        # No detections this frame — age and clean up stale tracks based on elapsed time
        if not detected_boxes:
            for oid in list(self.objects):
                obj = self.objects[oid]
                elapsed = now - obj["last_seen"]
                if elapsed > self._max_disappeared_time_for(obj["class"]):
                    self._deregister(oid)
            return self.objects

        # Pre-compute incoming centroids
        in_centroids: List[Tuple[int, int]] = []
        in_bboxes:    List[List[int]] = []
        in_classes:   List[str] = []
        in_confs:     List[float] = []

        for det in detected_boxes:
            in_centroids.append(self._centroid(det["bbox"]))
            in_bboxes.append(det["bbox"])
            in_classes.append(det["class"])
            in_confs.append(det["confidence"])

        # No existing tracks — register everything
        if not self.objects:
            for i in range(len(in_centroids)):
                self._register(in_centroids[i], in_bboxes[i], in_classes[i], in_confs[i])
            return self.objects

        # Build pairwise (distance, obj_idx, in_idx) list for matching
        obj_ids = list(self.objects.keys())
        pairs: List[Tuple[float, int, int]] = []

        for o_i, oid in enumerate(obj_ids):
            obj = self.objects[oid]
            for i_i in range(len(in_centroids)):
                # Ensure classes match
                if obj["class"] != in_classes[i_i]:
                    continue
                dist = self._distance(obj["centroid"], in_centroids[i_i])
                max_d = self._max_distance_for(obj["class"])
                if dist <= max_d:
                    pairs.append((dist, o_i, i_i))

        # Sort globally by distance so the best (closest) pairs are assigned first
        pairs.sort(key=lambda x: x[0])

        used_objects: set = set()
        used_inputs:  set = set()

        for dist, o_i, i_i in pairs:
            if o_i in used_objects or i_i in used_inputs:
                continue

            oid = obj_ids[o_i]
            self.objects[oid].update({
                "centroid":   in_centroids[i_i],
                "bbox":       in_bboxes[i_i],
                "confidence": in_confs[i_i],
                "last_seen":  now,
                "duration":   now - self.objects[oid]["first_seen"],
            })

            used_objects.add(o_i)
            used_inputs.add(i_i)

        # Age and drop unmatched existing tracks
        for o_i, oid in enumerate(obj_ids):
            if o_i not in used_objects:
                obj = self.objects[oid]
                elapsed = now - obj["last_seen"]
                if elapsed > self._max_disappeared_time_for(obj["class"]):
                    self._deregister(oid)

        # Register genuinely new detections
        for i_i in range(len(in_centroids)):
            if i_i not in used_inputs:
                self._register(in_centroids[i_i], in_bboxes[i_i], in_classes[i_i], in_confs[i_i])

        # Refresh duration for all active tracks
        for oid in list(self.objects):
            self.objects[oid]["duration"] = now - self.objects[oid]["first_seen"]

        return self.objects

    def is_visible(self, object_id: int, threshold_seconds: float = 0.35) -> bool:
        """
        Returns True if the object has been actively seen in the current frame
        or within a tiny fraction of a second, preventing ghosting artifact lag.
        """
        obj = self.objects.get(object_id)
        if not obj:
            return False
        return (time.time() - obj["last_seen"]) <= threshold_seconds
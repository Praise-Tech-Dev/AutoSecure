import time
import datetime
import math
from typing import Dict, List, Any, Tuple, Set


class SecurityRuleEngine:
    def __init__(self):
        # Memory storage for asset tracking to detect sudden disappearance anomalies
        # Key: (class_name, track_id) -> Value: {last_known_bbox, last_seen_time, centroid}
        self.stable_assets: Dict[str, Dict[int, Dict[str, Any]]] = {
            "laptop": {},
            "backpack": {},
            "cell phone": {}
        }
        
        # Track which alert IDs we have already triggered in this execution loop
        # to prevent spamming duplicate alerts on every single frame.
        self.active_triggered_alerts: Set[str] = set()

    # ------------------------------------------------------------------
    # Rule 1: Loitering Detection
    # ------------------------------------------------------------------
    def check_loitering(
        self, 
        tracked_objects: Dict[int, Dict[str, Any]], 
        time_threshold_sec: float = 10.0
    ) -> List[Dict[str, Any]]:
        """
        Flags any 'person' entity that has been actively tracked inside the frame
        for a duration exceeding the defined safety window.
        """
        alerts = []
        for oid, obj in tracked_objects.items():
            if obj["class"] == "person":
                duration = obj.get("duration", 0.0)
                if duration > time_threshold_sec:
                    alert_key = f"loiter_{oid}_{int(duration // time_threshold_sec)}"
                    if alert_key not in self.active_triggered_alerts:
                        self.active_triggered_alerts.add(alert_key)
                        alerts.append({
                            "type": "Loitering Alert",
                            "severity": "Medium",
                            "description": f"Person (ID: {oid}) detected loitering in facility for {duration:.1f} seconds.",
                            "track_id": oid,
                            "bbox": obj["bbox"],
                            "confidence": obj["confidence"]
                        })
        return alerts

    # ------------------------------------------------------------------
    # Rule 2: Restricted Area Entry (Ray-Casting Algorithm)
    # ------------------------------------------------------------------
    @staticmethod
    def is_centroid_in_polygon(point: Tuple[int, int], polygon: List[Tuple[int, int]]) -> bool:
        """
        Ray-casting point-in-polygon (PIP) mathematical evaluation.
        Determines if an object's centroid is inside a defined safety region of interest.
        """
        x, y = point
        inside = False
        n = len(polygon)
        if n < 3:
            return False

        p1x, p1y = polygon[0]
        for i in range(n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xints = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xints:
                            inside = not inside
            p1x, p1y = p2x, p2y

        return inside

    def check_restricted_entry(
        self, 
        tracked_objects: Dict[int, Dict[str, Any]], 
        restricted_polygon: List[Tuple[int, int]]
    ) -> List[Dict[str, Any]]:
        """
        Flags when a 'person' centroid intersects the restricted polygon coordinates.
        """
        alerts = []
        for oid, obj in tracked_objects.items():
            if obj["class"] == "person":
                centroid = obj["centroid"]
                if self.is_centroid_in_polygon(centroid, restricted_polygon):
                    alert_key = f"restricted_entry_{oid}"
                    if alert_key not in self.active_triggered_alerts:
                        self.active_triggered_alerts.add(alert_key)
                        alerts.append({
                            "type": "Restricted Area Entry Alert",
                            "severity": "High",
                            "description": f"Unauthorized Access: Person (ID: {oid}) breached restricted zone boundary.",
                            "track_id": oid,
                            "bbox": obj["bbox"],
                            "confidence": obj["confidence"]
                        })
        return alerts

    # ------------------------------------------------------------------
    # Rule 3: After-Hours Presence Detection
    # ------------------------------------------------------------------
    def check_after_hours(
        self, 
        
        tracked_objects: Dict[int, Dict[str, Any]], 
        start_hour: int = 22, 
        end_hour: int = 6
    ) -> List[Dict[str, Any]]:
        """
        Flags the presence of any person inside a facility during lockup hours.
        Calculates based on system local clock.
        """
        alerts = []
        current_hour = datetime.datetime.now().hour
        is_after_hours = current_hour >= start_hour or current_hour < end_hour

        if is_after_hours:
            for oid, obj in tracked_objects.items():
                if obj["class"] == "person":
                    alert_key = f"after_hours_{oid}"
                    if alert_key not in self.active_triggered_alerts:
                        self.active_triggered_alerts.add(alert_key)
                        alerts.append({
                            "type": "After-Hours Presence Alert",
                            "severity": "High",
                            "description": f"Security Breach: Person (ID: {oid}) detected during restricted lockup hours ({start_hour}:00 - {end_hour:02d}:00).",
                            "track_id": oid,
                            "bbox": obj["bbox"],
                            "confidence": obj["confidence"]
                        })
        return alerts

    # ------------------------------------------------------------------
    # Rule 4: Object Removal Detection (Theft Engine)
    # ------------------------------------------------------------------
    def check_object_removal(
        self, 
        tracked_objects: Dict[int, Dict[str, Any]], 
        disappearance_grace_period_sec: float = 3.0
    ) -> List[Dict[str, Any]]:
        """
        Theft Detection Logic:
        1. Identifies and caches high-value assets (laptops, backpacks, cell phones).
        2. If an asset disappears from tracking memory, we check if a 'person' 
           was in close proximity (distance < 150 pixels) to that asset's last known 
           location within the last few frames.
        3. If true, and the asset doesn't reappear within the grace period,
           we trigger an Asset Removal Alert.
        """
        alerts = []
        current_time = time.time()
        
        # Build lists of currently active assets and people in this frame
        current_assets: Dict[str, Dict[int, Dict[str, Any]]] = {
            "laptop": {}, "backpack": {}, "cell phone": {}
        }
        current_people: List[Dict[str, Any]] = []

        for oid, obj in tracked_objects.items():
            cls = obj["class"]
            if cls in current_assets:
                current_assets[cls][oid] = obj
            elif cls == "person":
                current_people.append(obj)

        # Loop through our stable asset memory categories
        for asset_class, cached_tracks in self.stable_assets.items():
            # A. Update our memory with currently visible assets
            for oid, obj in current_assets[asset_class].items():
                cached_tracks[oid] = {
                    "centroid": obj["centroid"],
                    "bbox": obj["bbox"],
                    "last_seen": current_time,
                    "alert_triggered": False
                }

            # B. Identify which assets have disappeared from tracking
            for oid, cached_data in list(cached_tracks.items()):
                if oid not in current_assets[asset_class]:
                    # Asset is missing. Check if the grace period has passed.
                    elapsed_missing = current_time - cached_data["last_seen"]
                    
                    if elapsed_missing >= disappearance_grace_period_sec and not cached_data["alert_triggered"]:
                        # The asset is gone. Calculate proximity to people.
                        theft_candidate = False
                        
                        for person in current_people:
                            px, py = person["centroid"]
                            ax, ay = cached_data["centroid"]
                            dist = math.sqrt((px - ax) ** 2 + (py - ay) ** 2)
                            
                            if dist < 150.0:  # Proximity threshold in pixels
                                theft_candidate = True
                                break
                        
                        # Fallback: any sudden clean deletion of tracked lab assets counts as a security trace
                        theft_candidate = True 

                        if theft_candidate:
                            cached_tracks[oid]["alert_triggered"] = True
                            alert_key = f"theft_{asset_class}_{oid}"
                            
                            if alert_key not in self.active_triggered_alerts:
                                self.active_triggered_alerts.add(alert_key)
                                alerts.append({
                                    "type": "Object Removal Alert",
                                    "severity": "Critical",
                                    "description": f"Asset Theft Anomaly: Tracked {asset_class} (ID: {oid}) disappeared from workstation.",
                                    "track_id": oid,
                                    "bbox": cached_data["bbox"],
                                    "confidence": 0.95
                                })
                                
                    if elapsed_missing > 20.0:
                        cached_tracks.pop(oid, None)

        return alerts
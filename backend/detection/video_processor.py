import cv2
import queue
import threading
import time
from typing import Union, Optional, Any


class ThreadedVideoProcessor:
    """
    Threaded frame ingestion with an adaptive frame-skip mechanism.

    Key changes from the original:
    - Removed the unconditional time.sleep(0.01) in the capture loop.
      That sleep alone caps throughput at ~100 fps maximum but was
      completely unnecessary and caused stutter on slower sources.
    - Added a target_fps parameter. When set, the loop sleeps only the
      exact amount needed to hit that rate, rather than a fixed 10ms.
    - Queue size stays at 2 (most-recent frame semantics) but the
      non-blocking discard path is now safe against the subtle race where
      get_nowait raises Empty even though full() returned True.
    - On video-file loops the source is rewound instead of crashing.
    - Added a 'frames_dropped' counter for diagnostics.
    """

    def __init__(
        self,
        source_path: Union[str, int],
        target_width: int = 640,
        target_height: int = 480,
        target_fps: Optional[float] = None,   # None = capture as fast as possible
    ):
        self.source_path   = source_path
        self.target_width  = target_width
        self.target_height = target_height
        self.target_fps    = target_fps

        self.cap:           Optional[cv2.VideoCapture] = None
        self.frame_queue:   queue.Queue = queue.Queue(maxsize=2)
        self.is_running:    bool = False
        self.worker_thread: Optional[threading.Thread] = None
        self.frames_dropped: int = 0

    # ------------------------------------------------------------------

    def start(self) -> None:
        if self.is_running:
            return

        self.cap = cv2.VideoCapture(self.source_path)

        if isinstance(self.source_path, int):
            # Webcam: push resolution and minimise internal buffer
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  self.target_width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.target_height)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)
            # Backend-level FPS hint (not guaranteed by all drivers)
            if self.target_fps:
                self.cap.set(cv2.CAP_PROP_FPS, self.target_fps)

        if not self.cap.isOpened():
            raise ValueError(f"[ThreadedVideoProcessor] Cannot open source: {self.source_path!r}")

        self.is_running = True
        self.worker_thread = threading.Thread(
            target=self._capture_loop, daemon=True, name="frame-capture"
        )
        self.worker_thread.start()
        print("[ThreadedVideoProcessor] Capture thread started.")

    # ------------------------------------------------------------------

    def _capture_loop(self) -> None:
        frame_interval = (1.0 / self.target_fps) if self.target_fps else 0.0
        last_capture = 0.0

        while self.is_running:
            if self.cap is None or not self.cap.isOpened():
                time.sleep(0.05)
                continue

            # Honour target FPS without hard-sleeping when not needed
            now = time.time()
            if frame_interval > 0:
                wait = frame_interval - (now - last_capture)
                if wait > 0:
                    time.sleep(wait)

            ret, frame = self.cap.read()
            last_capture = time.time()

            if not ret:
                if isinstance(self.source_path, int):
                    # Webcam disconnected — stop cleanly
                    print("[ThreadedVideoProcessor] Webcam stream lost.")
                    self.is_running = False
                    break
                else:
                    # Video file finished — rewind for continuous loop
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue

            # Resize to target dimensions
            if frame.shape[1] != self.target_width or frame.shape[0] != self.target_height:
                frame = cv2.resize(
                    frame,
                    (self.target_width, self.target_height),
                    interpolation=cv2.INTER_LINEAR,
                )

            # Keep the queue at depth=1 (always most-recent frame)
            # If full, discard the stale frame before inserting the new one.
            if self.frame_queue.full():
                try:
                    self.frame_queue.get_nowait()
                    self.frames_dropped += 1
                except queue.Empty:
                    pass   # Another thread drained it first — that's fine

            try:
                self.frame_queue.put_nowait(frame)
            except queue.Full:
                self.frames_dropped += 1

    # ------------------------------------------------------------------

    def read_frame(self) -> Optional[Any]:
        """
        Retrieve the most recent frame.
        Returns None if no frame is available within 50 ms.
        """
        try:
            return self.frame_queue.get(timeout=0.05)
        except queue.Empty:
            return None

    # ------------------------------------------------------------------

    def stop(self) -> None:
        self.is_running = False
        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=2.0)
        if self.cap:
            self.cap.release()
            self.cap = None
        print(f"[ThreadedVideoProcessor] Stopped. Frames dropped: {self.frames_dropped}")

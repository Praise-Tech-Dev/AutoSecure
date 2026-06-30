import cv2
import threading

from detection.frame_buffer import latest_frames, frame_lock

workers = {}


class CameraWorker:

    def __init__(self, camera):
        self.camera = camera
        self.running = False
        self.thread = None

    def start(self):
        if self.running:
            return

        self.running = True
        self.thread = threading.Thread(
            target=self.run,
            daemon=True,
        )
        self.thread.start()

    def stop(self):
        self.running = False

    def run(self):

        source = self.camera.stream_source

        if source.isdigit():
            source = int(source)

        cap = cv2.VideoCapture(source)

        while self.running:

            ret, frame = cap.read()

            if not ret:
                break

            frame = cv2.resize(frame, (640, 480))

            with frame_lock:
                latest_frames[self.camera.id] = frame.copy()

        # Detection happens separately
        self.process_detection(frame)

        cap.release()


def start_camera(camera):

    if camera.id not in workers:

        worker = CameraWorker(camera)
        worker.start()

        workers[camera.id] = worker

    return workers[camera.id]
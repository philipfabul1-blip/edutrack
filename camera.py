"""ESP32-S3 camera (MJPEG over Wi-Fi) with laptop-webcam fallback.
A background thread always keeps the newest frame, so the picture
doesn't lag behind when recognition is slow."""
import threading
import time
import cv2
import config


class Camera:
    def __init__(self):
        self.cap = None
        self.source = None
        self.frame = None
        self.running = False
        self.lock = threading.Lock()

    def _open(self):
        print(f"Connecting to ESP32-S3 camera: {config.ESP32_STREAM_URL}")
        cap = cv2.VideoCapture(config.ESP32_STREAM_URL)
        if cap.isOpened():
            self.source = "esp32"
            print("✅ ESP32-S3 camera connected.")
            return cap
        cap.release()
        print("❌ Could not reach the ESP32-S3 camera.")
        if config.USE_LAPTOP_CAMERA_FALLBACK:
            print("   Trying laptop camera instead...")
            cap = cv2.VideoCapture(config.LAPTOP_CAMERA_INDEX)
            if cap.isOpened():
                self.source = "laptop"
                print("✅ Laptop camera opened.")
                return cap
            cap.release()
        return None

    def start(self):
        self.cap = self._open()
        if self.cap is None:
            return False
        self.running = True
        threading.Thread(target=self._loop, daemon=True).start()
        for _ in range(100):               # wait up to ~5 s for first frame
            if self.frame is not None:
                break
            time.sleep(0.05)
        return self.frame is not None

    def _loop(self):
        fails = 0
        while self.running:
            ok, frame = self.cap.read()
            if ok:
                fails = 0
                with self.lock:
                    self.frame = frame
                continue
            fails += 1
            time.sleep(0.05)
            if fails > 40 and self.source == "esp32":   # stream dropped
                print("⚠️ ESP32 stream lost, reconnecting...")
                self.cap.release()
                self.cap = cv2.VideoCapture(config.ESP32_STREAM_URL)
                fails = 0
                time.sleep(1)

    def read(self):
        with self.lock:
            return None if self.frame is None else self.frame.copy()

    def stop(self):
        self.running = False
        time.sleep(0.1)
        if self.cap is not None:
            self.cap.release()
        cv2.destroyAllWindows()

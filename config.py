"""EduTrack settings - edit this file only."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---- ESP32-S3 camera -------------------------------------------------------
# Flash the Arduino "CameraWebServer" example to the ESP32-S3, open the Serial
# Monitor, and copy the IP address it prints. The MJPEG stream is normally on
# port 81 at /stream.
ESP32_STREAM_URL = "http://192.168.1.100:81/stream"

# If the ESP32 can't be reached, use the laptop webcam instead.
USE_LAPTOP_CAMERA_FALLBACK = True
LAPTOP_CAMERA_INDEX = 0

# ---- Face recognition ------------------------------------------------------
FACE_TOLERANCE = 0.50      # lower = stricter (0.4 strict ... 0.6 loose)
PROCESS_EVERY_N_FRAMES = 3 # recognise every Nth frame (speed on slow PCs)
DOWNSCALE = 0.5            # shrink frame before recognition (speed)
ENROLL_SHOTS = 5           # photos captured when enrolling a face

# ---- Attendance ------------------------------------------------------------
MARK_ABSENT_ON_EXIT = True # students not seen are logged "Absent" at the end

# ---- Files (all next to the scripts) ---------------------------------------
GENDER_M_FILE = os.path.join(BASE_DIR, "gender_m.txt")
GENDER_F_FILE = os.path.join(BASE_DIR, "gender_f.txt")
SECTION_FILE = os.path.join(BASE_DIR, "section.txt")
ATTENDANCE_LOG = os.path.join(BASE_DIR, "attendance_log.txt")
FACES_DIR = os.path.join(BASE_DIR, "faces")
ENCODINGS_FILE = os.path.join(BASE_DIR, "face_encodings.pkl")

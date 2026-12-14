"""Face enrolment + recognition (uses the `face_recognition` library).
Faces are linked to students by LRN."""
import os
import pickle
import shutil
import cv2
import numpy as np
import face_recognition
import config


# ---------------- encodings store ----------------
def load_encodings():
    """Returns {lrn: [encoding, ...]}"""
    if os.path.exists(config.ENCODINGS_FILE):
        with open(config.ENCODINGS_FILE, "rb") as f:
            return pickle.load(f)
    return {}


def save_encodings(data):
    with open(config.ENCODINGS_FILE, "wb") as f:
        pickle.dump(data, f)


def delete_face(lrn):
    data = load_encodings()
    data.pop(lrn, None)
    save_encodings(data)
    shutil.rmtree(os.path.join(config.FACES_DIR, lrn), ignore_errors=True)


# ---------------- enrolment ----------------
def enroll_student(student, cam):
    """Capture face photos from the live camera. SPACE = capture, Q = cancel."""
    lrn = student["lrn"]
    folder = os.path.join(config.FACES_DIR, lrn)
    os.makedirs(folder, exist_ok=True)
    encodings = []
    title = f"Enroll: {student['name']}"
    print(f"Enrolling {student['name']}. Look at the camera, press SPACE to capture "
          f"({config.ENROLL_SHOTS} shots, vary angle slightly). Q = cancel.")

    while len(encodings) < config.ENROLL_SHOTS:
        frame = cam.read()
        if frame is None:
            if cv2.waitKey(30) & 0xFF == ord("q"):
                break
            continue
        view = frame.copy()
        cv2.putText(view, f"{len(encodings)}/{config.ENROLL_SHOTS}  SPACE=capture  Q=cancel",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.imshow(title, view)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == 32:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            locs = face_recognition.face_locations(rgb)
            if len(locs) != 1:
                print(f"  ⚠️ Found {len(locs)} faces - need exactly 1. Try again.")
                continue
            enc = face_recognition.face_encodings(rgb, locs)[0]
            encodings.append(enc)
            cv2.imwrite(os.path.join(folder, f"{len(encodings)}.jpg"), frame)
            print(f"  ✅ Captured {len(encodings)}/{config.ENROLL_SHOTS}")

    cv2.destroyWindow(title)
    if len(encodings) == config.ENROLL_SHOTS:
        data = load_encodings()
        data[lrn] = encodings
        save_encodings(data)
        print(f"✅ Face enrolled for {student['name']}.")
        return True
    print("Enrollment cancelled - nothing saved.")
    shutil.rmtree(folder, ignore_errors=True)
    return False


# ---------------- recognition ----------------
def recognize(frame, known):
    """Returns list of (lrn_or_None, (top, right, bottom, left)) in full-frame pixels."""
    s = config.DOWNSCALE
    small = cv2.resize(frame, (0, 0), fx=s, fy=s)
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    locs = face_recognition.face_locations(rgb, model="hog")
    encs = face_recognition.face_encodings(rgb, locs)

    flat_lrn, flat_enc = [], []
    for lrn, lst in known.items():
        for e in lst:
            flat_lrn.append(lrn)
            flat_enc.append(e)

    results = []
    for (t, r, b, l), enc in zip(locs, encs):
        lrn = None
        if flat_enc:
            dist = face_recognition.face_distance(flat_enc, enc)
            best = int(np.argmin(dist))
            if dist[best] <= config.FACE_TOLERANCE:
                lrn = flat_lrn[best]
        box = tuple(int(v / s) for v in (t, r, b, l))
        results.append((lrn, box))
    return results

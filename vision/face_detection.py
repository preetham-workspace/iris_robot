"""Camera capture, face recognition greeting, and voice/CLI face enrollment."""

import os
import pickle
import sys
import time

import cv2
import face_recognition
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import EMBEDDINGS_DIR
from vision.face_recognition_engine import load_known_faces, recognize_face


def get_camera(size=(640, 480)):
    """Initialize and start a Picamera2 stream in OpenCV BGR byte order."""
    from picamera2 import Picamera2

    picam2 = Picamera2()
    config = picam2.create_preview_configuration(main={"size": size, "format": "RGB888"})
    picam2.configure(config)
    picam2.start()
    time.sleep(0.8)
    return picam2


def start_camera(timeout=10):
    """Compatibility helper for vision/test_vision.py."""
    name = scan_and_recognize_face(timeout=timeout)
    print("Vision test result:", name)
    return name


def scan_and_recognize_face(timeout=5):
    """Scan frames until a known face is confirmed twice, or timeout expires."""
    print("📷 Initializing camera...")
    picam2 = None

    try:
        picam2 = get_camera()
    except Exception as e:
        print("❌ Camera init failed:", e)
        return "No Face"

    print("📷 Scanning face...")
    start_time = time.time()
    face_hits = {}
    saw_unknown = False

    try:
        while time.time() - start_time < timeout:
            try:
                frame = picam2.capture_array()
                if frame is None:
                    continue

                name = recognize_face(frame)
                print("🔍 Detected:", name)

                if name == "Unknown":
                    saw_unknown = True
                elif name != "No Face":
                    face_hits[name] = face_hits.get(name, 0) + 1
                    if face_hits[name] >= 2:
                        print("✅ CONFIRMED:", name)
                        return name

                time.sleep(0.12)
            except Exception as e:
                print("⚠️ Frame error:", e)
                break
    finally:
        if picam2 is not None:
            try:
                picam2.stop()
            finally:
                picam2.close()

    print("📷 Scan complete")
    if face_hits or saw_unknown:
        return "Unknown"
    return "No Face"


def enroll_face_samples(name, sample_target=6, timeout=12):
    """Capture face samples from camera, save averaged embedding, and reload known faces."""
    clean_name = " ".join((name or "").strip().lower().split())
    if not clean_name:
        return False

    os.makedirs(EMBEDDINGS_DIR, exist_ok=True)
    try:
        cam = get_camera()
    except Exception as exc:
        print("❌ Camera init failed for enrollment:", exc)
        return False

    encodings = []
    start_time = time.time()
    try:
        while len(encodings) < sample_target:
            if time.time() - start_time > timeout:
                break

            frame = cam.capture_array()
            if frame is None:
                continue

            if frame.ndim == 3 and frame.shape[2] == 4:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGRA2RGB)
            else:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb = cv2.resize(rgb, (0, 0), fx=0.5, fy=0.5)

            faces = face_recognition.face_locations(rgb)
            if len(faces) != 1:
                time.sleep(0.15)
                continue

            try:
                enc = face_recognition.face_encodings(rgb, faces)[0]
                encodings.append(enc)
                print(f"✅ Enrolled sample {len(encodings)}/{sample_target} for {clean_name}")
            except Exception as exc:
                print("⚠️ Encoding failed:", exc)

            time.sleep(0.15)
    finally:
        try:
            cam.stop()
        finally:
            cam.close()

    if len(encodings) < 3:
        print("❌ Not enough clear face samples for enrollment")
        return False

    final_encoding = np.mean(encodings, axis=0)
    file_path = os.path.join(EMBEDDINGS_DIR, f"{clean_name}.pkl")
    with open(file_path, "wb") as f:
        pickle.dump(final_encoding, f)

    load_known_faces()
    print(f"✅ Saved face embedding -> {file_path}")
    return True

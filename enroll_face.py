import os
import pickle
import sys
import time

import cv2
import face_recognition
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import EMBEDDINGS_DIR
from vision.face_detection import get_camera

EMBED_DIR = EMBEDDINGS_DIR
os.makedirs(EMBED_DIR, exist_ok=True)


def enroll_face(name):
    """Capture 10 face samples from the camera and save the averaged 128-d embedding."""
    cam = get_camera()
    encodings = []

    print("📷 Capturing face samples...")
    sample_target = 10
    timeout = 30
    start_time = time.time()

    try:
        while len(encodings) < sample_target:
            if time.time() - start_time > timeout:
                print("❌ Enrollment timed out")
                break

            frame = cam.capture_array()
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb = cv2.resize(rgb, (0, 0), fx=0.5, fy=0.5)

            faces = face_recognition.face_locations(rgb)
            if len(faces) != 1:
                time.sleep(0.2)
                continue

            try:
                enc = face_recognition.face_encodings(rgb, faces)[0]
                encodings.append(enc)
                print(f"✅ Captured {len(encodings)}/{sample_target}")
            except Exception as exc:
                print("⚠️ Encoding failed:", exc)

            time.sleep(0.2)
    finally:
        try:
            cam.stop()
        finally:
            cam.close()

    if len(encodings) < 3:
        print("❌ Failed to capture enough samples")
        return False

    final_encoding = np.mean(encodings, axis=0)
    file_path = os.path.join(EMBED_DIR, f"{name}.pkl")

    with open(file_path, "wb") as f:
        pickle.dump(final_encoding, f)

    print(f"✅ Face saved for {name} -> {file_path}")
    return True


if __name__ == "__main__":
    person_name = input("Enter person's name: ").strip().lower()
    if person_name:
        enroll_face(person_name)

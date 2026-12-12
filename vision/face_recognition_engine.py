import os
import pickle
import sys

import cv2
import face_recognition
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import EMBEDDINGS_DIR

EMBED_DIR = EMBEDDINGS_DIR

known_faces = []
known_names = []


def load_known_faces(embed_dir=EMBED_DIR):
    """Load all .pkl 128-d face embeddings from embed_dir."""
    known_faces.clear()
    known_names.clear()
    print("🔵 Loading trained faces...")

    if not os.path.exists(embed_dir):
        return

    for file in sorted(os.listdir(embed_dir)):
        if not file.endswith(".pkl"):
            continue
        name = os.path.splitext(file)[0]
        try:
            with open(os.path.join(embed_dir, file), "rb") as f:
                enc = np.asarray(pickle.load(f), dtype=np.float64)
            if enc.shape != (128,):
                continue
            known_faces.append(enc)
            known_names.append(name)
            print("Loaded:", name)
        except Exception as e:
            print("❌ Failed loading:", file, e)


load_known_faces()


def recognize_face(frame):
    """Identify a face in a BGR/BGRA frame. Returns name, 'Unknown', or 'No Face'."""
    try:
        if frame is None:
            return "No Face"

        if frame.ndim == 3 and frame.shape[2] == 4:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGRA2RGB)
        else:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        small = cv2.resize(rgb, (0, 0), fx=0.5, fy=0.5)
        face_locations = face_recognition.face_locations(small)

        if not face_locations:
            return "No Face"

        encodings = face_recognition.face_encodings(small, face_locations)

        for enc in encodings:
            if not known_faces:
                return "Unknown"

            distances = face_recognition.face_distance(known_faces, enc)
            best_idx = int(np.argmin(distances))

            if distances[best_idx] < 0.55:
                return known_names[best_idx]

        return "Unknown"

    except Exception as e:
        print("❌ Recognition error:", e)
        return "Unknown"

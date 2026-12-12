"""CLI helper to enroll a person's face embedding into priya_robot/embeddings."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from vision.face_detection import enroll_face_samples


def enroll_face(name):
    return enroll_face_samples(name, sample_target=10, timeout=30)


if __name__ == "__main__":
    person_name = input("Enter person's name: ").strip().lower()
    if person_name:
        enroll_face(person_name)

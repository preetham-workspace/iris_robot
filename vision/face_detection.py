import time

from picamera2 import Picamera2
from vision.face_recognition_engine import recognize_face


def get_camera(size=(640, 480)):
    """Initialize and start a Picamera2 stream in OpenCV BGR byte order."""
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

from picamera2 import Picamera2
import time

picam2 = Picamera2()
picam2.start()

print("Camera started successfully")

for i in range(10):
    frame = picam2.capture_array()
    print("Frame captured:", frame.shape)
    time.sleep(1)

print("Camera test finished")
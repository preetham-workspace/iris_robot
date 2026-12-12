"""Shared, thread-safe PCA9685 ServoKit access and smooth easing for head/hand servos."""

import math
import threading
from time import sleep

_kit = None
_kit_lock = threading.Lock()
_servo_lock = threading.Lock()


def get_servo_kit():
    """Return a shared ServoKit(channels=16) instance, or None if unavailable."""
    global _kit
    with _kit_lock:
        if _kit is not None:
            return _kit
        try:
            from adafruit_servokit import ServoKit

            _kit = ServoKit(channels=16)
        except Exception as exc:
            print(f"⚠️ ServoKit unavailable: {exc}")
            _kit = None
        return _kit


def get_servo_lock():
    """Return the shared lock synchronizing servo channel writes."""
    return _servo_lock


def ease_servo(servo, start, end, step_delay=0.015, should_stop=None, on_angle=None):
    """Smoothly move a servo from start to end using cosine ease-in-out."""
    if start == end:
        if servo is not None:
            with _servo_lock:
                servo.angle = end
        if on_angle:
            on_angle(end)
        return end

    steps = max(int(abs(end - start)), 1)
    last_angle = start
    for i in range(1, steps + 1):
        if should_stop and should_stop():
            return last_angle
        t = (1.0 - math.cos(math.pi * i / steps)) * 0.5
        angle = start + (end - start) * t
        if servo is not None:
            with _servo_lock:
                servo.angle = angle
        last_angle = angle
        if on_angle:
            on_angle(angle)
        sleep(step_delay)
    return end

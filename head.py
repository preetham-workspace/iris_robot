"""Head servo control with thread-safe movement and responsive idle scanning."""

import threading
from time import sleep

from servo_driver import ease_servo, get_servo_kit, get_servo_lock

LEFT = 70
CENTER = 120
RIGHT = 160

CURRENT_POS = CENTER
running = False

_head_servo = None
_wake_event = threading.Event()
_servo_lock = get_servo_lock()


def _get_head_servo():
    global _head_servo
    if _head_servo is not None:
        return _head_servo
    kit = get_servo_kit()
    if kit is None:
        return None
    _head_servo = kit.servo[0]
    _head_servo.set_pulse_width_range(500, 3000)
    return _head_servo


def move_smooth(start, end, delay=0.015, allow_interrupt=True):
    """Smoothly move the head servo between angles under the servo lock."""
    global CURRENT_POS
    head = _get_head_servo()
    if head is None:
        CURRENT_POS = end
        return

    def _should_stop():
        return allow_interrupt and not running and end != CENTER

    def _on_angle(angle):
        global CURRENT_POS
        CURRENT_POS = angle

    ease_servo(head, start, end, step_delay=delay, should_stop=_should_stop, on_angle=_on_angle)


def head_center():
    """Stop idle scanning and move the head smoothly to CENTER."""
    global running
    running = False
    _wake_event.set()
    move_smooth(CURRENT_POS, CENTER, allow_interrupt=False)


def _interruptible_sleep(seconds):
    """Sleep up to `seconds`, waking early if state changes."""
    _wake_event.clear()
    _wake_event.wait(timeout=seconds)


def idle_loop():
    """Background loop that gently pans the head while `running` is True."""
    while True:
        if running:
            move_smooth(CURRENT_POS, LEFT, 0.02)
            _interruptible_sleep(1)
            if not running:
                continue

            move_smooth(LEFT, RIGHT, 0.02)
            _interruptible_sleep(1)
            if not running:
                continue

            move_smooth(RIGHT, CENTER, 0.02)
            head = _get_head_servo()
            if head is not None:
                with _servo_lock:
                    head.angle = None

            _interruptible_sleep(60)
        else:
            _interruptible_sleep(0.5)


def start_idle():
    """Enable idle head scanning immediately."""
    global running
    running = True
    _wake_event.set()


def stop_idle():
    """Disable idle head scanning immediately."""
    global running
    running = False
    _wake_event.set()


threading.Thread(target=idle_loop, daemon=True).start()

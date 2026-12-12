"""Hand/bouquet servo control using shared ServoKit driver."""

from time import sleep

from servo_driver import ease_servo, get_servo_kit, get_servo_lock

DOWN = 0
UP = 60

_hand_servo = None
_servo_lock = get_servo_lock()


def _get_hand_servo():
    global _hand_servo
    if _hand_servo is not None:
        return _hand_servo
    kit = get_servo_kit()
    if kit is None:
        return None
    _hand_servo = kit.servo[1]
    _hand_servo.set_pulse_width_range(500, 3000)
    _hand_servo.actuation_range = 270
    return _hand_servo


def move_smooth(start, end, delay=0.012):
    """Smoothly move the bouquet servo between start and end angles."""
    hand = _get_hand_servo()
    if hand is None:
        return
    ease_servo(hand, start, end, step_delay=delay)


def hand_up():
    move_smooth(DOWN, UP)


def hand_down():
    move_smooth(UP, DOWN)
    hand = _get_hand_servo()
    if hand is not None:
        with _servo_lock:
            hand.angle = None


def give_bouquet():
    hand_up()
    sleep(3)
    hand_down()


if __name__ == "__main__":
    print("Bouquet Mode")
    hand = _get_hand_servo()
    if hand is not None:
        with _servo_lock:
            hand.angle = DOWN
    sleep(1)
    give_bouquet()
    print("Done")

"""IRIS main robot control loop (wake, face greeting, chat, bouquet)."""

import os
import sys
import time

import requests

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from brain.chat_brain import clear_history, generate_reply_with_meta
from config import UI_BASE_URL
from hand import give_bouquet
from head import head_center, start_idle, stop_idle
from robot_logger import log_conversation, log_event
from vision.face_detection import scan_and_recognize_face
from voice.speaker import speak
from voice.speech_to_text import listen

ROBOT_NAME = "Iris"

WAKE_WORDS = ["iris", "hey iris", "hello iris", "hi iris"]
WAKE_COOLDOWN = 2

ROBOT_STATE = "SLEEP"
CURRENT_STATE = None
current_visitor = None
last_wake_time = 0


def update_ui(mode=None, question=None, answer=None, speak_trigger=False):
    """Push state updates to ui_server safely."""
    try:
        payload = {}
        if mode is not None:
            payload["mode"] = mode
        if question is not None:
            payload["question"] = question
        if answer is not None:
            payload["answer"] = answer
        if speak_trigger:
            payload["speak"] = True

        requests.post(f"{UI_BASE_URL}/update", json=payload, timeout=2)
    except Exception:
        pass


def set_state(new_state):
    """Transition robot state and mirror mode to the UI."""
    global CURRENT_STATE
    if CURRENT_STATE == new_state:
        return
    prev = CURRENT_STATE
    CURRENT_STATE = new_state
    print("STATE ->", new_state)
    log_event("STATE", f"{prev or 'INIT'} -> {new_state}")
    update_ui(mode=new_state.lower())


def wake_word_detected(text):
    global last_wake_time
    text = (text or "").lower().strip()
    if not text:
        return False
    if time.time() - last_wake_time < WAKE_COOLDOWN:
        return False
    if any(word in text for word in WAKE_WORDS):
        last_wake_time = time.time()
        return True
    return False


def is_sleep_command(text):
    text = text.lower()
    return any(x in text for x in ["sleep", "bye", "stop"])


def is_bouquet_command(text):
    text = text.lower()
    keys = ["flower", "flowers", "rose", "give flower", "offer flowers"]
    return any(k in text for k in keys)


def greet_user():
    """Scan camera for a known face and deliver personalized greeting."""
    global current_visitor
    try:
        name = scan_and_recognize_face()
    except Exception as exc:
        print("⚠️ Face scan error:", exc)
        log_event("VISION", f"Face scan error: {exc}", level="ERROR")
        name = "No Face"

    log_event("VISION", f"Face scan result: {name}")

    if name == "No Face":
        current_visitor = None
        reply = "I cannot see anyone. How can I help you?"
    elif name == "Unknown":
        current_visitor = None
        reply = "Hello. I don't think we have met yet. How can I help you?"
    else:
        current_visitor = name
        reply = f"Hello {name}. Nice to see you again. How can I help you?"

    log_conversation(question="[WAKE_GREETING]", answer=reply, visitor=current_visitor, source="greeting")
    set_state("SPEAKING")
    update_ui(answer=reply, speak_trigger=True)
    speak(reply)


def chat_mode():
    global ROBOT_STATE, current_visitor
    silent_turns = 0
    while ROBOT_STATE == "CHAT":
        stop_idle()
        set_state("LISTENING")

        command = listen(on_processing=lambda: set_state("THINKING")).strip()
        if not command:
            silent_turns += 1
            if silent_turns >= 3:
                log_event("SLEEP", "Auto-sleeping after 3 silent turns")
                set_state("SPEAKING")
                update_ui(question="", answer="Going back to sleep", speak_trigger=True)
                speak("Going back to sleep")
                clear_history()
                current_visitor = None
                ROBOT_STATE = "SLEEP"
                start_idle()
                return
            continue

        silent_turns = 0
        text = command.lower()

        if is_sleep_command(text):
            reply = "Going back to sleep"
            log_event("SLEEP", f"Sleep command received: {command!r}")
            log_conversation(question=command, answer=reply, visitor=current_visitor, source="command")
            set_state("SPEAKING")
            update_ui(question=command, answer=reply, speak_trigger=True)
            speak(reply)
            clear_history()
            current_visitor = None
            ROBOT_STATE = "SLEEP"
            start_idle()
            return

        if is_bouquet_command(text):
            reply = "Presenting flowers now"
            log_event("ACTION", f"Bouquet gesture triggered by: {command!r}")
            log_conversation(question=command, answer=reply, visitor=current_visitor, source="command")
            set_state("SPEAKING")
            update_ui(question=command, answer=reply, speak_trigger=True)
            speak(reply)
            give_bouquet()
            continue

        set_state("THINKING")
        update_ui(question=command, answer="")

        t0 = time.time()
        reply, source = generate_reply_with_meta(command, visitor_name=current_visitor)
        latency_ms = int((time.time() - t0) * 1000)
        log_conversation(
            question=command,
            answer=reply,
            visitor=current_visitor,
            source=source,
            latency_ms=latency_ms,
        )

        set_state("SPEAKING")
        update_ui(answer=reply, speak_trigger=True)
        speak(reply)


def sleep_mode():
    global ROBOT_STATE, current_visitor
    clear_history()
    current_visitor = None
    set_state("SLEEP")
    start_idle()

    while ROBOT_STATE == "SLEEP":
        try:
            text = listen(wake_mode=True).strip()
        except Exception as exc:
            print("⚠️ Wake listen error:", exc)
            log_event("STT", f"Wake listen error: {exc}", level="ERROR")
            time.sleep(1)
            continue

        if wake_word_detected(text):
            log_event("WAKE", f"Wake word detected: {text!r}")
            stop_idle()
            head_center()

            set_state("SPEAKING")
            update_ui(question="", answer="Yes?", speak_trigger=True)
            speak("Yes?")

            greet_user()
            ROBOT_STATE = "CHAT"
            return


def main_loop():
    log_event("SYSTEM", "IRIS main loop started")
    start_idle()
    while True:
        if ROBOT_STATE == "SLEEP":
            sleep_mode()
        elif ROBOT_STATE == "CHAT":
            chat_mode()


if __name__ == "__main__":
    main_loop()

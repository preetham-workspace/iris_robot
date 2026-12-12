"""IRIS main robot control loop (wake, face greeting, chat, bouquet)."""

import os
import re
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
from vision.face_detection import enroll_face_samples, scan_and_recognize_face
from voice.speaker import speak
from voice.speech_to_text import listen, listen_utterance

ROBOT_NAME = "Iris"

WAKE_WORDS = ["iris", "hey iris", "hello iris", "hi iris"]
WAKE_COOLDOWN = 2

ROBOT_STATE = "SLEEP"
CURRENT_STATE = None
current_visitor = None
awaiting_name = False
chat_lang = "auto"
last_wake_time = 0

_NON_NAME_WORDS = {
    "what", "who", "where", "when", "why", "how", "which", "tell", "say",
    "can", "could", "would", "do", "does", "did", "is", "are", "was", "were",
    "no", "nope", "skip", "cancel", "nothing", "sleep", "bye", "stop", "flower",
    "flowers", "rose", "hello", "hi", "hey", "iris", "yes", "yeah", "ok", "okay",
}


def extract_visitor_name(text, allow_bare=False):
    """Extract a clean person name from utterances like 'my name is Rahul' or 'Rahul'."""
    cleaned = re.sub(r"[^\w\s]", " ", (text or "").strip())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return None

    lower = cleaned.lower()
    patterns = (
        r"^(?:hi|hello|hey)?\s*(?:iris\s+)?my name is\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)$",
        r"^(?:hi|hello|hey)?\s*(?:iris\s+)?i am\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)$",
        r"^(?:hi|hello|hey)?\s*(?:iris\s+)?i m\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)$",
        r"^(?:you can\s+)?call me\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)$",
        r"^this is\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)$",
    )
    for pat in patterns:
        m = re.match(pat, lower)
        if m:
            candidate = m.group(1).strip()
            words = candidate.split()
            if words and not any(w in _NON_NAME_WORDS for w in words):
                return candidate.title()

    if allow_bare:
        words = lower.split()
        if 1 <= len(words) <= 2 and all(w.isalpha() and len(w) >= 2 for w in words):
            if not any(w in _NON_NAME_WORDS for w in words):
                return " ".join(words).title()

    return None


def update_ui(mode=None, question=None, answer=None, speak_trigger=False, streaming=False):
    """Push state updates to ui_server safely."""
    try:
        payload = {"streaming": bool(streaming)}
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
    global current_visitor, awaiting_name
    try:
        name = scan_and_recognize_face()
    except Exception as exc:
        print("⚠️ Face scan error:", exc)
        log_event("VISION", f"Face scan error: {exc}", level="ERROR")
        name = "No Face"

    log_event("VISION", f"Face scan result: {name}")

    if name == "No Face":
        current_visitor = None
        awaiting_name = False
        reply = "I cannot see anyone. How can I help you?"
    elif name == "Unknown":
        current_visitor = None
        awaiting_name = True
        reply = "Hello. I don't think we have met yet. What is your name?"
    else:
        current_visitor = name
        awaiting_name = False
        reply = f"Hello {name}. Nice to see you again. How can I help you?"

    log_conversation(question="[WAKE_GREETING]", answer=reply, visitor=current_visitor, source="greeting")
    set_state("SPEAKING")
    update_ui(answer=reply, speak_trigger=True)
    speak(reply)


def _handle_voice_enrollment(command, candidate_name):
    """Enroll a visitor's face by voice and greet them by name."""
    global current_visitor, awaiting_name
    awaiting_name = False
    current_visitor = candidate_name

    prep_msg = f"Nice to meet you, {candidate_name}. Please look at the camera for a moment."
    set_state("SPEAKING")
    update_ui(question=command, answer=prep_msg, speak_trigger=True)
    speak(prep_msg)

    set_state("THINKING")
    enrolled = enroll_face_samples(candidate_name, sample_target=6, timeout=10)
    if enrolled:
        log_event("VISION", f"Voice-enrolled visitor: {candidate_name}")
        reply = f"Got it, {candidate_name}. I will remember you next time. How can I help you?"
    else:
        log_event("VISION", f"Voice enrollment missed face for: {candidate_name}", level="WARNING")
        reply = f"Nice to meet you, {candidate_name}. How can I help you?"

    log_conversation(question=command, answer=reply, visitor=current_visitor, source="enrollment")
    set_state("SPEAKING")
    update_ui(question=command, answer=reply, speak_trigger=True)
    speak(reply)


def chat_mode():
    global ROBOT_STATE, current_visitor, awaiting_name, chat_lang
    silent_turns = 0
    while ROBOT_STATE == "CHAT":
        stop_idle()
        set_state("LISTENING")

        command, confident, lang, heard_speech = listen_utterance(
            on_processing=lambda: set_state("THINKING"),
            preferred_lang=chat_lang,
        )
        command = command.strip()

        if heard_speech and (not confident or not command):
            silent_turns = 0
            clarify = "Sorry, I did not catch that clearly. Could you please repeat?"
            log_event("STT", f"Low confidence utterance ({command!r}), asked to repeat")
            set_state("SPEAKING")
            update_ui(question=command or "...", answer=clarify, speak_trigger=True)
            speak(clarify)
            continue

        if not command:
            silent_turns += 1
            if silent_turns >= 3:
                log_event("SLEEP", "Auto-sleeping after 3 silent turns")
                set_state("SPEAKING")
                update_ui(question="", answer="Going back to sleep", speak_trigger=True)
                speak("Going back to sleep")
                clear_history()
                current_visitor = None
                awaiting_name = False
                chat_lang = "auto"
                ROBOT_STATE = "SLEEP"
                start_idle()
                return
            continue

        silent_turns = 0
        text = command.lower()

        if any(p in text for p in (
            "speak in telugu", "telugu mode", "talk in telugu",
            "తెలుగులో", "టాక్ ఇన్ తెలుగు", "స్పీక్ ఇన్ తెలుగు", "తెలుగు మోడ్",
        )):
            chat_lang = "te"
            reply = "సరే, నేను తెలుగులో మాట్లాడుతాను."
            log_event("LANG", "Switched chat language to Telugu")
            log_conversation(question=command, answer=reply, visitor=current_visitor, source="command")
            set_state("SPEAKING")
            update_ui(question=command, answer=reply, speak_trigger=True)
            speak(reply)
            continue

        if any(p in text for p in (
            "speak in english", "english mode", "talk in english",
            "ఇంగ్లీష్", "టాక్ ఇన్ ఇంగ్లీష్", "స్పీక్ ఇన్ ఇంగ్లీష్",
        )):
            chat_lang = "en"
            reply = "Okay, I will speak in English."
            log_event("LANG", "Switched chat language to English")
            log_conversation(question=command, answer=reply, visitor=current_visitor, source="command")
            set_state("SPEAKING")
            update_ui(question=command, answer=reply, speak_trigger=True)
            speak(reply)
            continue

        if is_sleep_command(text) or any(p in text for p in ("నిద్ర", "బై", "ఆపు")):
            reply = "Going back to sleep"
            log_event("SLEEP", f"Sleep command received: {command!r}")
            log_conversation(question=command, answer=reply, visitor=current_visitor, source="command")
            set_state("SPEAKING")
            update_ui(question=command, answer=reply, speak_trigger=True)
            speak(reply)
            clear_history()
            current_visitor = None
            awaiting_name = False
            chat_lang = "auto"
            ROBOT_STATE = "SLEEP"
            start_idle()
            return

        if awaiting_name or (current_visitor is None and "my name is" in text):
            candidate = extract_visitor_name(command, allow_bare=awaiting_name)
            awaiting_name = False
            if candidate:
                _handle_voice_enrollment(command, candidate)
                continue

        if is_bouquet_command(text) or "పువ్వు" in text:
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
        reply, source = generate_reply_with_meta(
            command,
            visitor_name=current_visitor,
            language=lang,
            on_partial=lambda partial: update_ui(mode="speaking", answer=partial, streaming=True),
        )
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
    global ROBOT_STATE, current_visitor, awaiting_name, chat_lang
    clear_history()
    current_visitor = None
    awaiting_name = False
    chat_lang = "auto"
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

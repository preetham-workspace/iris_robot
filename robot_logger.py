"""Persistent rotating logs for robot events and visitor Q&A conversations."""

from datetime import datetime
import json
import logging
from logging.handlers import RotatingFileHandler
import os
import sys
import threading

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import LOGS_DIR

os.makedirs(LOGS_DIR, exist_ok=True)

EVENTS_LOG_PATH = os.path.join(LOGS_DIR, "robot_events.log")
CONVERSATIONS_LOG_PATH = os.path.join(LOGS_DIR, "conversations.log")
CONVERSATIONS_JSONL_PATH = os.path.join(LOGS_DIR, "conversations.jsonl")

_lock = threading.Lock()
_initialized = False
_event_logger = None
_conv_logger = None


def _ensure_loggers():
    global _initialized, _event_logger, _conv_logger
    if _initialized:
        return

    with _lock:
        if _initialized:
            return

        _event_logger = logging.getLogger("iris.events")
        _event_logger.setLevel(logging.INFO)
        _event_logger.propagate = False
        if not _event_logger.handlers:
            ev_handler = RotatingFileHandler(
                EVENTS_LOG_PATH, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
            )
            ev_handler.setFormatter(
                logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", "%Y-%m-%d %H:%M:%S")
            )
            _event_logger.addHandler(ev_handler)

        _conv_logger = logging.getLogger("iris.conversations")
        _conv_logger.setLevel(logging.INFO)
        _conv_logger.propagate = False
        if not _conv_logger.handlers:
            conv_handler = RotatingFileHandler(
                CONVERSATIONS_LOG_PATH, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
            )
            conv_handler.setFormatter(logging.Formatter("%(message)s"))
            _conv_logger.addHandler(conv_handler)

        _initialized = True


def log_event(category, message, level="INFO"):
    """Append a structured robot operational event to logs/robot_events.log."""
    _ensure_loggers()
    line = f"{category.upper()} | {message}"
    lvl = level.upper()
    if lvl == "ERROR":
        _event_logger.error(line)
    elif lvl in ("WARN", "WARNING"):
        _event_logger.warning(line)
    else:
        _event_logger.info(line)


def log_conversation(question, answer, visitor=None, source="llm", latency_ms=None):
    """Record a visitor Q&A pair to both conversations.log and conversations.jsonl."""
    _ensure_loggers()
    ts = datetime.now().astimezone().isoformat(timespec="seconds")
    who = visitor if visitor and visitor not in ("No Face", "Unknown") else "Visitor"
    latency_str = f", {latency_ms}ms" if latency_ms is not None else ""

    human_line = f"[{ts}] ({who}) Q: {question} | A: {answer} [{source}{latency_str}]"
    record = {
        "timestamp": ts,
        "visitor": who,
        "question": question,
        "answer": answer,
        "source": source,
        "latency_ms": latency_ms,
    }

    with _lock:
        _conv_logger.info(human_line)
        with open(CONVERSATIONS_JSONL_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

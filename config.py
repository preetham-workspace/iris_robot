"""Shared paths and runtime configuration for priya_robot."""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

EMBEDDINGS_DIR = os.path.join(BASE_DIR, "embeddings")
MODELS_DIR = os.path.join(BASE_DIR, "models")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
CAMPUS_INFO_PATH = os.path.join(BASE_DIR, "brain", "campus_info.md")
VOSK_MODEL_PATH = os.path.join(MODELS_DIR, "vosk-model-small-en-us-0.15")
WHISPER_MODEL_DIR = os.path.join(MODELS_DIR, "whisper")
WHISPER_MODEL_SIZE = os.environ.get("PRIYA_WHISPER_MODEL", "tiny.en")
STT_MODE = os.environ.get("PRIYA_STT_MODE", "whisper")
STT_LANGUAGE = os.environ.get("PRIYA_STT_LANG", "en-IN")
_QWEN_PATH = os.path.join(MODELS_DIR, "llm", "qwen2.5-1.5b-instruct-q4_k_m.gguf")
_TINYLLAMA_PATH = os.path.join(MODELS_DIR, "llm", "tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf")
LLM_MODEL_PATH = _QWEN_PATH if os.path.exists(_QWEN_PATH) else _TINYLLAMA_PATH

UI_BASE_URL = os.environ.get("PRIYA_UI_URL", "http://127.0.0.1:5000")
UI_PORT = int(os.environ.get("PRIYA_UI_PORT", "5000"))
CONTROLLER_PORT = int(os.environ.get("IDEAL_CONTROLLER_PORT", "5001"))

SERIAL_PORT = os.environ.get("PRIYA_SERIAL_PORT", "/dev/ttyACM0")
SERIAL_BAUD = int(os.environ.get("PRIYA_SERIAL_BAUD", "115200"))

MIC_PREFERRED_NAME = "olio"
MIC_FALLBACK_DEVICE = "hw:2,0"

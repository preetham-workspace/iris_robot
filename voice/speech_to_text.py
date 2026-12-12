"""Speech-to-text with clean 48->16 kHz filtering, pre-roll VAD, Vosk wake-word, and Whisper/Google chat STT."""

from collections import deque
import json
import os
import queue
import sys
import time

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi
import sounddevice as sd
from vosk import KaldiRecognizer, Model

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import (
    MIC_FALLBACK_DEVICE,
    MIC_PREFERRED_NAME,
    STT_LANGUAGE,
    STT_MODE,
    VOSK_MODEL_PATH,
    WHISPER_MODEL_DIR,
    WHISPER_MODEL_SIZE,
)

INPUT_RATE = 48000
TARGET_RATE = 16000
DECIMATE_FACTOR = INPUT_RATE // TARGET_RATE  # 3
BLOCK_SIZE = 4800  # 100 ms @ 48 kHz

PRE_ROLL_CHUNKS = 5  # 500 ms pre-roll so initial syllables are never clipped
SILENCE_THRESHOLD = 180.0
MAX_SILENCE_SEC = 1.4
MAX_LISTEN_SEC = 12.0
MIN_SPEECH_SEC = 0.35

WAKE_GRAMMAR = '["iris", "hey iris", "hello iris", "hi iris", "[unk]"]'
WAKE_PHRASES = ("iris", "hey iris", "hello iris", "hi iris")

WHISPER_PROMPT = (
    "IRIS campus assistant robot, Preetham, principal, Dr. T. Srikanth, "
    "college, department, canteen, library, flower, bouquet, sleep."
)

# Stateful 80 Hz - 7.2 kHz bandpass filter at 48 kHz removes DC/rumble & aliases cleanly across chunks.
_FILTER_SOS = butter(4, [80.0, 7200.0], btype="bandpass", fs=INPUT_RATE, output="sos")
_filter_zi = sosfilt_zi(_FILTER_SOS) * 0.0

vosk_model = Model(VOSK_MODEL_PATH)
_whisper_model = None
q = queue.Queue(maxsize=80)
stream = None
_calibrated_threshold = None


def _get_whisper_model():
    """Lazy-load faster-whisper model from local cache (downloads once if missing)."""
    global _whisper_model
    if _whisper_model is not None:
        return _whisper_model
    try:
        from faster_whisper import WhisperModel

        os.makedirs(WHISPER_MODEL_DIR, exist_ok=True)
        local_only = os.path.isdir(WHISPER_MODEL_DIR) and bool(os.listdir(WHISPER_MODEL_DIR))
        _whisper_model = WhisperModel(
            WHISPER_MODEL_SIZE,
            device="cpu",
            compute_type="int8",
            cpu_threads=4,
            download_root=WHISPER_MODEL_DIR,
            local_files_only=local_only,
        )
        print(f"🧠 Whisper STT ({WHISPER_MODEL_SIZE}) ready")
    except Exception as exc:
        print(f"⚠️ Whisper STT unavailable ({exc}); falling back cleanly")
        _whisper_model = False
    return _whisper_model


def resolve_mic_device():
    """Find the preferred USB mic device index by name, falling back cleanly."""
    try:
        devices = sd.query_devices()
        for idx, dev in enumerate(devices):
            if dev.get("max_input_channels", 0) > 0 and MIC_PREFERRED_NAME in dev.get("name", "").lower():
                return idx
        for idx, dev in enumerate(devices):
            if dev.get("max_input_channels", 0) > 0:
                return idx
    except Exception as exc:
        print(f"⚠️ Audio device query failed: {exc}")
    return MIC_FALLBACK_DEVICE


def _downsample_clean(indata_mono: np.ndarray) -> bytes:
    """Filter and decimate 48 kHz int16 mono audio to 16 kHz int16 bytes without block artifacts."""
    global _filter_zi
    filtered, _filter_zi = sosfilt(_FILTER_SOS, indata_mono.astype(np.float32), zi=_filter_zi)
    decimated = np.clip(filtered[::DECIMATE_FACTOR], -32768.0, 32767.0).astype(np.int16)
    return decimated.tobytes()


def audio_callback(indata, frames, time_info, status):
    if status:
        print("⚠️ audio status:", status)
    try:
        pcm_16k = _downsample_clean(indata[:, 0])
        if q.full():
            q.get_nowait()
        q.put_nowait(pcm_16k)
    except Exception:
        pass


def rms(audio_bytes: bytes) -> float:
    samples = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32)
    if len(samples) == 0:
        return 0.0
    return float(np.sqrt(np.mean(samples ** 2)))


def init_stream():
    global stream, _calibrated_threshold, _filter_zi
    if stream is not None and stream.active:
        return

    _filter_zi = sosfilt_zi(_FILTER_SOS) * 0.0
    # Preload Whisper before starting the audio stream so startup doesn't overflow the queue.
    if os.environ.get("PRIYA_STT_MODE", STT_MODE).lower() in ("whisper", "auto", "google"):
        _get_whisper_model()

    mic_device = resolve_mic_device()
    print(f"🎤 Mic initializing (device={mic_device})...")

    stream = sd.InputStream(
        samplerate=INPUT_RATE,
        device=mic_device,
        channels=1,
        dtype="int16",
        blocksize=BLOCK_SIZE,
        callback=audio_callback,
    )
    stream.start()
    time.sleep(0.35)
    _calibrated_threshold = calibrate_threshold()
    print("✅ Mic ready")


def calibrate_threshold():
    start = time.time()
    noise = []
    while time.time() - start < 0.6:
        try:
            chunk = q.get_nowait()
            val = rms(chunk)
            if val < 1500:
                noise.append(val)
        except queue.Empty:
            time.sleep(0.02)

    if noise:
        base = float(np.median(noise))
        threshold = min(max(base * 1.6, 180.0), 650.0)
        print(f"🔊 Filtered Ambient RMS: {base:.1f} → threshold: {threshold:.1f}")
        return threshold

    print(f"🔊 Using fallback threshold: {SILENCE_THRESHOLD}")
    return float(SILENCE_THRESHOLD)


def _drain_queue():
    while not q.empty():
        try:
            q.get_nowait()
        except queue.Empty:
            break


def _listen_wake() -> str:
    """Fast continuous offline Vosk wake-word listener (no syllable clipping)."""
    recognizer = KaldiRecognizer(vosk_model, TARGET_RATE, WAKE_GRAMMAR)
    recognizer.SetWords(True)
    print("🎤 Listening (wake)...")

    start_time = time.time()
    while time.time() - start_time < 10.0:
        try:
            data = q.get(timeout=0.5)
        except queue.Empty:
            continue

        if recognizer.AcceptWaveform(data):
            text = json.loads(recognizer.Result()).get("text", "").strip()
            if any(p in text for p in WAKE_PHRASES):
                print("🗣️ Wake recognized:", text)
                return text
        else:
            partial = json.loads(recognizer.PartialResult()).get("partial", "").strip()
            if any(p in partial for p in WAKE_PHRASES):
                print("🗣️ Wake recognized (partial):", partial)
                return partial

    final_text = json.loads(recognizer.FinalResult()).get("text", "").strip()
    if any(p in final_text for p in WAKE_PHRASES):
        print("🗣️ Wake final:", final_text)
        return final_text
    return ""


_HALLUCINATION_PHRASES = {
    "thank you", "thank you.", "thanks for watching", "thanks for watching.",
    "you", "the", "a", "um", "uh", "hmm", "subtitle", "subtitles",
}


def _is_low_quality_transcript(text: str, avg_logprob: float = 0.0, duration: float = 1.0) -> bool:
    cleaned = (text or "").strip().lower()
    if not cleaned or len(cleaned) <= 1:
        return True
    if cleaned in _HALLUCINATION_PHRASES and duration < 1.0:
        return True
    if avg_logprob < -1.35:
        return True
    return False


def _transcribe_whisper(pcm_bytes: bytes):
    wm = _get_whisper_model()
    if not wm:
        return "", False, "en", -2.0
    audio_f32 = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    segments, info = wm.transcribe(
        audio_f32,
        language="en",
        beam_size=1,
        best_of=1,
        vad_filter=True,
        no_speech_threshold=0.6,
        condition_on_previous_text=False,
        initial_prompt=WHISPER_PROMPT,
    )
    kept = []
    logprobs = []
    for s in segments:
        if getattr(s, "no_speech_prob", 0.0) > 0.72:
            continue
        t = s.text.strip()
        if t:
            kept.append(t)
            logprobs.append(getattr(s, "avg_logprob", -0.5))

    text = " ".join(kept).strip()
    avg_lp = float(np.mean(logprobs)) if logprobs else -2.0
    lang = getattr(info, "language", "en") or "en"
    duration = len(pcm_bytes) / (TARGET_RATE * 2)
    confident = not _is_low_quality_transcript(text, avg_logprob=avg_lp, duration=duration)
    return text, confident, lang, avg_lp


def _transcribe_google(pcm_bytes: bytes, google_lang: str = None):
    import speech_recognition as sr

    target_lang = google_lang or STT_LANGUAGE
    recognizer = sr.Recognizer()
    audio = sr.AudioData(pcm_bytes, TARGET_RATE, 2)
    text = recognizer.recognize_google(audio, language=target_lang).strip()
    short_lang = "te" if target_lang.lower().startswith("te") else "en"
    confident = bool(text) and len(text) > 1
    return text, confident, short_lang


def _transcribe_vosk(pcm_bytes: bytes):
    recognizer = KaldiRecognizer(vosk_model, TARGET_RATE)
    recognizer.AcceptWaveform(pcm_bytes)
    text = json.loads(recognizer.FinalResult()).get("text", "").strip()
    confident = bool(text) and len(text.split()) >= 1 and len(text) > 2
    return text, confident, "en"


def _transcribe_utterance(pcm_bytes: bytes, preferred_lang: str = "auto"):
    mode = os.environ.get("PRIYA_STT_MODE", STT_MODE).lower()

    if preferred_lang == "te":
        try:
            text, conf, lang = _transcribe_google(pcm_bytes, google_lang="te-IN")
            if text:
                return text, conf, lang
        except Exception as exc:
            print(f"⚠️ Google Telugu STT failed ({exc}); falling back to English Whisper...")

    if mode == "google":
        try:
            text, conf, lang = _transcribe_google(pcm_bytes, google_lang=STT_LANGUAGE)
            if text:
                return text, conf, lang
        except Exception as exc:
            print(f"⚠️ Google STT failed ({exc}); using Whisper...")

    if mode in ("whisper", "auto", "google"):
        try:
            text, conf, lang, avg_lp = _transcribe_whisper(pcm_bytes)
            # If auto English+Telugu is enabled and Whisper is unsure (< -0.58 logprob), check Google Telugu.
            if preferred_lang == "auto" and avg_lp < -0.58:
                try:
                    te_text, te_conf, _ = _transcribe_google(pcm_bytes, google_lang="te-IN")
                    if te_text and te_conf:
                        return te_text, True, "te"
                except Exception:
                    pass
            if text:
                return text, conf, lang
        except Exception as exc:
            print(f"⚠️ Whisper STT failed ({exc}); using Vosk...")

    if mode == "auto":
        try:
            text, conf, lang = _transcribe_google(pcm_bytes)
            if text:
                return text, conf, lang
        except Exception:
            pass

    return _transcribe_vosk(pcm_bytes)


def _listen_chat(on_processing=None, preferred_lang="auto"):
    """Capture a complete utterance with pre-roll VAD and return (text, confident, lang, heard_audio)."""
    threshold = _calibrated_threshold or calibrate_threshold()
    pre_roll = deque(maxlen=PRE_ROLL_CHUNKS)
    recorded = bytearray()

    print(f"🎤 Listening (chat, lang={preferred_lang})...")
    start_time = time.time()
    last_speech = None
    heard = False
    speech_chunks = 0

    while True:
        now = time.time()
        if now - start_time > MAX_LISTEN_SEC:
            break
        if heard and last_speech and (now - last_speech > MAX_SILENCE_SEC):
            break
        if not heard and (now - start_time > 8.0):
            return "", True, "en", False

        try:
            chunk = q.get(timeout=0.5)
        except queue.Empty:
            continue

        energy = rms(chunk)
        if not heard:
            pre_roll.append(chunk)
            if energy >= threshold:
                heard = True
                speech_chunks = 1
                last_speech = now
                for prev in pre_roll:
                    recorded.extend(prev)
                pre_roll.clear()
        else:
            recorded.extend(chunk)
            if energy >= threshold * 0.75:
                speech_chunks += 1
                last_speech = now

    duration = len(recorded) / (TARGET_RATE * 2)
    if duration < MIN_SPEECH_SEC or speech_chunks < 2:
        return "", True, "en", False

    if on_processing:
        try:
            on_processing()
        except Exception:
            pass

    text, confident, lang = _transcribe_utterance(bytes(recorded), preferred_lang=preferred_lang)
    text = (text or "").strip()
    if text:
        print(f"🗣️ Recognized ({lang}, conf={confident}): {text}")
    return text, confident, lang, True


def listen_utterance(on_processing=None, preferred_lang="auto"):
    """Capture a chat utterance, returning (text, confident, lang, heard_speech)."""
    try:
        from voice import speaker

        if speaker.speaking:
            return "", True, "en", False
    except Exception:
        pass

    init_stream()
    _drain_queue()
    return _listen_chat(on_processing=on_processing, preferred_lang=preferred_lang)


def listen(wake_mode=False, on_processing=None):
    """Capture a single utterance from the mic, returning recognized text or ''."""
    try:
        from voice import speaker

        if speaker.speaking:
            return ""
    except Exception:
        pass

    init_stream()
    _drain_queue()

    if wake_mode:
        return _listen_wake()
    text, confident, _, _ = _listen_chat(on_processing=on_processing)
    return text if confident else ""

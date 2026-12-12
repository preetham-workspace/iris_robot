"""Text-to-speech with online gTTS and automatic offline espeak fallback."""

import os
import shutil
import subprocess
import tempfile
import time

import pygame

speaking = False
_mixer_ready = False
_mixer_checked = False

try:
    from main import set_state
except Exception:
    def set_state(x):
        pass


def _ensure_mixer():
    """Initialize pygame.mixer lazily and safely."""
    global _mixer_ready, _mixer_checked
    if _mixer_ready and pygame.mixer.get_init():
        return True
    if _mixer_checked and not _mixer_ready:
        return False
    _mixer_checked = True
    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
        _mixer_ready = True
        return True
    except Exception as exc:
        print("⚠️ Audio mixer unavailable (visual caption mode):", exc)
        _mixer_ready = False
        return False


def _visual_speak_pause(text):
    """Hold speaking animation long enough for the user to read the caption."""
    words = len((text or "").split())
    time.sleep(min(max(words * 0.25, 0.9), 4.0))


def _play_audio_file(path):
    """Play an MP3 or WAV file via pygame.mixer, falling back to aplay for WAV."""
    if _ensure_mixer():
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.05)
        return True

    if path.endswith(".wav") and shutil.which("aplay"):
        subprocess.run(["aplay", "-q", path], check=False)
        return True

    return False


def _speak_online(text):
    """Generate and play speech with gTTS (requires internet)."""
    from gtts import gTTS

    lang = "te" if any("\u0c00" <= ch <= "\u0c7f" for ch in (text or "")) else "en"
    fd, filename = tempfile.mkstemp(prefix="iris_gtts_", suffix=".mp3")
    os.close(fd)
    try:
        tts = gTTS(text=text, lang=lang, tld="com")
        tts.save(filename)
        return _play_audio_file(filename)
    finally:
        if os.path.exists(filename):
            os.remove(filename)


def _speak_offline(text):
    """Generate and play speech offline using espeak."""
    espeak_bin = shutil.which("espeak-ng") or shutil.which("espeak")
    if not espeak_bin:
        print("⚠️ Offline TTS unavailable: espeak not installed.")
        return False

    fd, filename = tempfile.mkstemp(prefix="iris_espeak_", suffix=".wav")
    os.close(fd)
    try:
        subprocess.run(
            [espeak_bin, "-s", "155", "-v", "en", "-w", filename, text],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return _play_audio_file(filename)
    finally:
        if os.path.exists(filename):
            os.remove(filename)


def speak(text):
    """Speak text using gTTS when online, falling back cleanly to offline espeak."""
    global speaking

    if not text or speaking:
        return

    mode = os.environ.get("PRIYA_TTS_MODE", "auto").lower()
    speaking = True
    set_state("SPEAKING")

    try:
        print(f"🔊 IRIS: {text}")
        if mode == "silent":
            _visual_speak_pause(text)
        elif mode == "offline":
            if not _speak_offline(text):
                _visual_speak_pause(text)
        elif mode == "online":
            if not _speak_online(text):
                _visual_speak_pause(text)
        else:
            if not _ensure_mixer():
                _visual_speak_pause(text)
            else:
                try:
                    _speak_online(text)
                except Exception as online_err:
                    print(f"⚠️ Online TTS failed ({online_err}); using offline espeak...")
                    _speak_offline(text)

        time.sleep(0.2)
    except Exception as exc:
        print("SPEAKER ERROR:", exc)
    finally:
        speaking = False
        set_state("LISTENING")

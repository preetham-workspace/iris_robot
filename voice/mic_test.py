"""Quick microphone stream test."""

import os
import sys

import sounddevice as sd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from voice.speech_to_text import resolve_mic_device


def cb(indata, frames, time_info, status):
    print("🔥 audio coming", frames, status or "")


device = resolve_mic_device()
print(f"Testing mic device: {device}")

with sd.InputStream(
    device=device,
    channels=1,
    samplerate=16000,
    callback=cb,
):
    input("Press Enter to stop\n")

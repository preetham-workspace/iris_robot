# Priya / IRIS Robot — Modifications & Notes

**Date:** 2026-12-11
**Project Root:** `/home/robo123/priya_robot`

---

## 1. Bugs & Flaws Fixed in `priya_robot`

### A. Central Config & Working-Directory-Independent Paths
- **Added [config.py](file:///home/robo123/priya_robot/config.py)** (previously empty): defines `BASE_DIR`, `EMBEDDINGS_DIR`, `VOSK_MODEL_PATH`, `LLM_MODEL_PATH`, `UI_BASE_URL`, `UI_PORT` (`5000`), `CONTROLLER_PORT` (`5001`), `SERIAL_PORT` (`/dev/ttyACM0`), `SERIAL_BAUD` (`115200`), and mic preferences.
- Updated [brain/chat_brain.py](file:///home/robo123/priya_robot/brain/chat_brain.py), [voice/speech_to_text.py](file:///home/robo123/priya_robot/voice/speech_to_text.py), [vision/face_recognition_engine.py](file:///home/robo123/priya_robot/vision/face_recognition_engine.py), [enroll_face.py](file:///home/robo123/priya_robot/enroll_face.py), and [main.py](file:///home/robo123/priya_robot/main.py) to resolve paths relative to `BASE_DIR` instead of the current working directory.

### B. Vision & Face Enrollment Fixes
- **[vision/face_detection.py](file:///home/robo123/priya_robot/vision/face_detection.py):** Added `get_camera()` (`Picamera2` configured in `RGB888`, `640x480`) and `start_camera()` so [enroll_face.py](file:///home/robo123/priya_robot/enroll_face.py) and [vision/test_vision.py](file:///home/robo123/priya_robot/vision/test_vision.py) no longer fail with `ImportError`. Guaranteed `picam2.stop()` + `picam2.close()` cleanup inside `finally`.
- **[vision/face_recognition_engine.py](file:///home/robo123/priya_robot/vision/face_recognition_engine.py):** Handles both 3-channel (`BGR`) and 4-channel (`BGRA`/`XBGR8888`) frames safely and validates `(128,)` `.pkl` embeddings.
- **[enroll_face.py](file:///home/robo123/priya_robot/enroll_face.py):** Uses `get_camera()`, cleans up camera on exit/timeout, averages samples with `numpy.mean`, and saves into `EMBEDDINGS_DIR`.

### C. Servo Concurrency & Sleep Responsiveness
- **Added [servo_driver.py](file:///home/robo123/priya_robot/servo_driver.py):** Shares a single lazy-initialized `ServoKit(channels=16)` and `threading.Lock` across servos, and catches I2C errors gracefully if the PCA9685 board is disconnected.
- **[head.py](file:///home/robo123/priya_robot/head.py) & [hand.py](file:///home/robo123/priya_robot/hand.py):** Synchronized servo writes under `get_servo_lock()`, and replaced `sleep(60)` in `head.py`'s `idle_loop()` with an interruptible `threading.Event().wait(...)` so `start_idle()` and `stop_idle()` take effect immediately.

### D. Brain Memory False-Match Fix
- **[brain/memory.py](file:///home/robo123/priya_robot/brain/memory.py):** Replaced unconditional `fuzz.partial_ratio > 80` with `token_sort_ratio` + length/word-boundary checks so short patterns like `"name"` no longer hijack unrelated questions like `"what is my name"`, while exact/full queries (`"what is your name"`, `"who is the principal"`) still match.

### E. Wake Words, Mic Detection & STT Improvements
- **[voice/speech_to_text.py](file:///home/robo123/priya_robot/voice/speech_to_text.py):**
  - Added `resolve_mic_device()` to find the `Olio` USB mic dynamically by name instead of hardcoding `hw:2,0` (falls back to `hw:2,0` if already open or unavailable).
  - Calibrates ambient noise threshold once during `init_stream()` instead of re-calibrating every 10 seconds in wake mode.
  - Aligned `WAKE_WORDS` grammar (`"iris"`, `"hey iris"`, `"hello iris"`, `"hi iris"`) with [main.py](file:///home/robo123/priya_robot/main.py).
- **[voice/mic_test.py](file:///home/robo123/priya_robot/voice/mic_test.py):** Fixed `SyntaxError` (`samplerate=16000`) and uses `resolve_mic_device()`.

### F. UI `speak_id` & Port 5000 Conflict Fix
- **[ui/ui_server.py](file:///home/robo123/priya_robot/ui/ui_server.py) & [ui/static/script.js](file:///home/robo123/priya_robot/ui/static/script.js) & [main.py](file:///home/robo123/priya_robot/main.py):**
  - `main.py` now sends `speak=True` on replies so `speak_id` increments in `ui_server.py` and repeated answers (e.g. `"Yes?"`, `"Going back to sleep"`) re-trigger UI typing/animation.
  - Browser `speechSynthesis` is now opt-in via `?browser_tts=1` (`http://192.168.5.97:5000/?browser_tts=1`) so it does not speak over `speaker.py`—while still letting you get audio on a phone/laptop browser when your Pi display has no speakers.
- **[IDEALCONTROLLER/backend/app.py](file:///home/robo123/priya_robot/IDEALCONTROLLER/backend/app.py):** Moved default port from `5000` to `5001` (configurable via `IDEAL_CONTROLLER_PORT`) to avoid colliding with `priya-ui.service`, and added a `threading.Lock` + exception handling around Arduino serial writes.

---

## 2. Offline Text-to-Speech (`voice/speaker.py`)

- Updated [voice/speaker.py](file:///home/robo123/priya_robot/voice/speaker.py) and populated [speech/tts.py](file:///home/robo123/priya_robot/speech/tts.py):
  - `pygame.mixer.init()` is now lazy and guarded so missing audio hardware never crashes startup.
  - Supports `PRIYA_TTS_MODE` (`auto` default, `online`, `offline`, `silent`):
    - **`auto`:** Tries online `gTTS`, and automatically falls back to offline `/usr/bin/espeak` -> WAV -> `pygame.mixer` / `aplay` if offline.
    - **`offline`:** Always uses `espeak` locally without internet.
    - **`silent`:** Logs `[🔊 IRIS: ...]` and updates UI state without waiting for audio playback.

---

## 3. Antigravity Skills & MCP Server Added

### Global Skills (`/home/robo123/.gemini/config/skills/`)
1. [priya-robot-ops/SKILL.md](file:///home/robo123/.gemini/config/skills/priya-robot-ops/SKILL.md): Runbook for restarting `priya-ui.service`, running `main.py` (`PRIYA_TTS_MODE`), enrolling faces, and managing `IDEALCONTROLLER` (`5001`).
2. [rpi-hardware-check/SKILL.md](file:///home/robo123/.gemini/config/skills/rpi-hardware-check/SKILL.md): Procedure for checking Pi 5 thermals/throttling, `imx708_wide` camera, `Olio` USB mic, I2C `0x40`, and `/dev/ttyACM0`.

### MCP Server ([mcp_config.json](file:///home/robo123/.gemini/config/mcp_config.json))
- Registered `priya-rpi` running [priya_rpi_mcp.py](file:///home/robo123/.gemini/config/mcp_servers/priya_rpi_mcp.py) (zero-dependency Python stdio MCP server) exposing:
  - `rpi_health`
  - `priya_ui_status`
  - `priya_set_ui_state`
  - `priya_list_enrolled_faces`
  - `priya_hardware_buses`

---

## 4. How to Apply Changes to Running Processes
At the time of these edits, `priya-ui.service` (PID `1074`) and `python main.py` (PID `358379`) were already running in memory. Restart them when ready so they load the updated files:
```bash
sudo systemctl restart priya-ui.service
```
And restart `main.py` from any directory:
```bash
/home/robo123/priya_robot/robot_env/bin/python /home/robo123/priya_robot/main.py
```

---

## 5. On-Screen Live Captions & Status Overlay (2026-12-12)
- **[ui/static/style.css](file:///home/robo123/priya_robot/ui/static/style.css):** Removed `display: none` from `#chat` (which was hiding all `You:` and `IRIS:` text) and styled `#chat` as a high-contrast caption box at the bottom of the screen, plus `#statusBadge` in the top-left.
- **[ui/templates/index.html](file:///home/robo123/priya_robot/ui/templates/index.html), [ui/static/style.css](file:///home/robo123/priya_robot/ui/static/style.css) & [ui/static/script.js](file:///home/robo123/priya_robot/ui/static/script.js):** Added live mode badge (`SLEEP — Say "Hey Iris"`, `LISTENING...`, `THINKING...`, `SPEAKING`), clean fallback status prompts when `answer` is empty, and redesigned the face with rounded pill eyes + catchlights, soft cheeks, curved sleepy eyelids, SVG smile, and animated voice bars while speaking.
- **[main.py](file:///home/robo123/priya_robot/main.py):** Also passes `question=command` to `update_ui(...)` on sleep and bouquet commands so every spoken command appears under `You:`.

---

## 6. Speech Recognition Upgrade (2026-12-12)
- **[config.py](file:///home/robo123/priya_robot/config.py) & [voice/speech_to_text.py](file:///home/robo123/priya_robot/voice/speech_to_text.py):**
  - Replaced per-chunk FFT `scipy.signal.resample` with stateful 48 kHz → 16 kHz bandpass filtering (`80–7200 Hz`) and `3:1` decimation (`sosfilt` with `zi` state), removing block-boundary distortion and ALSA `input overflow` glitches (`blocksize=4800`, default latency).
  - Removed initial-syllable clipping in wake mode (continuous Vosk grammar feed) and added a `500 ms` pre-roll buffer in chat VAD.
  - Installed `faster-whisper` (`tiny.en`, `int8`, cached in [models/whisper](file:///home/robo123/priya_robot/models/whisper)) and `SpeechRecognition` + `flac` for accurate chat transcription (`PRIYA_STT_MODE`: `whisper` default, `google`, `auto`, `vosk`).

---

## 7. Full System Improvements (2026-12-12)
- **Conversation Flow & Visual Caption Mode:**
  - [brain/memory.py](file:///home/robo123/priya_robot/brain/memory.py): Strips punctuation before QA pattern matching so Whisper output (`"What is your name?"`) matches cleanly.
  - [voice/speaker.py](file:///home/robo123/priya_robot/voice/speaker.py): Skips failing `gTTS`/ALSA calls automatically when no audio playback device is available and holds a proportional reading-time pause (`_visual_speak_pause()`).
  - [main.py](file:///home/robo123/priya_robot/main.py) & [voice/speech_to_text.py](file:///home/robo123/priya_robot/voice/speech_to_text.py): Switches UI to `THINKING` as soon as speech ends (`on_processing`) and auto-returns to `SLEEP` after 3 silent turns in `CHAT` mode.
- **LLM Brain Upgrade ([config.py](file:///home/robo123/priya_robot/config.py), [brain/chat_brain.py](file:///home/robo123/priya_robot/brain/chat_brain.py)):**
  - Switched default LLM to `qwen2.5-1.5b-instruct-q4_k_m.gguf` (`n_ctx=1024`, TinyLlama fallback) with rolling 3-turn history and recognized visitor-name context.
- **Face Recognition Fix ([vision/face_detection.py](file:///home/robo123/priya_robot/vision/face_detection.py)):**
  - Fixed `scan_and_recognize_face()` so unfamiliar visitors return `"Unknown"` instead of `"No Face"`, and removed stray `embeddings/Read Them.pkl`.
- **Servo Easing & Wheel Service ([servo_driver.py](file:///home/robo123/priya_robot/servo_driver.py), [head.py](file:///home/robo123/priya_robot/head.py), [hand.py](file:///home/robo123/priya_robot/hand.py)):**
  - Added shared cosine ease-in-out (`ease_servo()`) for smoother head and bouquet arm movements.
  - Added systemd service `priya-ideal.service` running `IDEALCONTROLLER/backend/app.py` on port `5001`.
- **Disk Cleanup & GitHub Repo:**
  - Removed ~4.55 GB of unused archives/models (`vosk-model-en-us-0.22`, `vosk-model-en-us-0.22.zip`, `vosk-model-small-en-us-0.15.zip`, `ngrok-v3-stable-linux-arm64.zip`).
  - Initialized Git (`main`), and pushed to `preetham-workspace/priya_robot`.

---

## 8. Persistent Activity & Conversation Logs (2026-12-12)
- **Added [robot_logger.py](file:///home/robo123/priya_robot/robot_logger.py)** and `LOGS_DIR` in [config.py](file:///home/robo123/priya_robot/config.py):
  - **`logs/robot_events.log`:** Rotating operational log (`SYSTEM`, `STATE`, `WAKE`, `VISION`, `ACTION`, `SLEEP`, `STT`).
  - **`logs/conversations.log` & `logs/conversations.jsonl`:** Records every visitor question, IRIS reply, recognized visitor name, source (`memory`/`visitor_lookup`/`llm`/`command`/`greeting`), and response latency (`ms`).
- Updated [brain/chat_brain.py](file:///home/robo123/priya_robot/brain/chat_brain.py) (`generate_reply_with_meta`) and [main.py](file:///home/robo123/priya_robot/main.py) to emit structured logs automatically.
- Excluded `logs/` in [.gitignore](file:///home/robo123/priya_robot/.gitignore).

---

## 9. V2 Features: Campus RAG, Streaming UI, STT Filtering, Voice Enrollment & English/Telugu (2026-12-12)
- **Campus Knowledge Base & Local RAG ([brain/campus_info.md](file:///home/robo123/priya_robot/brain/campus_info.md), [brain/rag.py](file:///home/robo123/priya_robot/brain/rag.py)):**
  - Added verified Ideal Institute of Technology, Kakinada facts (affiliation, EAMCET code `IDEL`, leadership, departments/HODs, placements, library/hostel/transport, contact info, and IRIS hardware/team) retrieved dynamically into Qwen2.5 prompts.
- **Streaming LLM Replies ([ui/ui_server.py](file:///home/robo123/priya_robot/ui/ui_server.py), [ui/static/script.js](file:///home/robo123/priya_robot/ui/static/script.js), [brain/chat_brain.py](file:///home/robo123/priya_robot/brain/chat_brain.py)):**
  - Streams partial LLM tokens to the UI live (`streaming=True`, `250 ms` UI polling).
- **STT Confidence & Clarification ([voice/speech_to_text.py](file:///home/robo123/priya_robot/voice/speech_to_text.py), [main.py](file:///home/robo123/priya_robot/main.py)):**
  - Filters `no_speech_prob > 0.72`, `avg_logprob < -1.35`, and common silence hallucinations; asks the visitor to repeat if audio was unclear.
- **Voice-Guided Visitor Enrollment ([vision/face_detection.py](file:///home/robo123/priya_robot/vision/face_detection.py), [enroll_face.py](file:///home/robo123/priya_robot/enroll_face.py), [main.py](file:///home/robo123/priya_robot/main.py)):**
  - When `"Unknown"` is detected on wake, IRIS asks for their name, captures 6 face samples via `enroll_face_samples()`, saves `embeddings/<name>.pkl`, and reloads known faces live.
- **English + Telugu Support ([brain/translator.py](file:///home/robo123/priya_robot/brain/translator.py), [voice/speech_to_text.py](file:///home/robo123/priya_robot/voice/speech_to_text.py), [voice/speaker.py](file:///home/robo123/priya_robot/voice/speaker.py)):**
  - Auto-detects Telugu when Whisper `avg_logprob < -0.58` via Google `te-IN` (or explicit `"speak in telugu"` / `"speak in english"` voice switches), translates through English QA/RAG/LLM, and replies in Telugu script (with Telugu TTS support in `speaker.py` and `script.js`).

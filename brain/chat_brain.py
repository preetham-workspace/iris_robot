"""Local Qwen2.5 / TinyLlama + QA memory reply generator with short-term conversation context."""

from collections import deque
import os
import sys

from llama_cpp import Llama

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from brain.memory import check_memory
from config import LLM_MODEL_PATH

print(f"🧠 Loading LLM brain ({os.path.basename(LLM_MODEL_PATH)})...")

llm = Llama(
    model_path=LLM_MODEL_PATH,
    n_ctx=1024,
    n_threads=4,
    n_batch=256,
    use_mmap=True,
    use_mlock=False,
    verbose=False,
)

print("🧠 Brain ready!")

_history = deque(maxlen=6)  # Up to 3 user/assistant turns


def clear_history():
    """Reset short-term conversation history (called on wake/sleep)."""
    _history.clear()


def _build_system_prompt(visitor_name=None):
    visitor_note = (
        f"The user's name is {visitor_name}. Address them naturally by name when helpful."
        if visitor_name and visitor_name not in ("No Face", "Unknown")
        else "You do not know the user's name unless they tell you."
    )
    return (
        "You are IRIS, a friendly campus assistant robot built by CSE and ECE students. "
        f"{visitor_note} "
        "Always reply in 1 short, complete sentence with no bullet points or markdown. "
        "Do not invent specific college dates, names, or facts you were not given; if you do not know a college fact, say 'I do not know that yet.'"
    )


def _trim_complete_sentence(text: str, max_len: int = 200) -> str:
    if len(text) <= max_len:
        return text
    clipped = text[:max_len]
    for sep in (". ", "! ", "? "):
        idx = clipped.rfind(sep)
        if idx > 20:
            return clipped[: idx + 1].strip()
    return (clipped.rsplit(" ", 1)[0] or clipped).strip()


def generate_reply_with_meta(prompt, visitor_name=None):
    """Generate a concise reply and return (reply_text, source) where source is memory/visitor_lookup/llm."""
    user_text = (prompt or "").strip()
    if not user_text:
        return "I did not catch that.", "empty"

    lowered = user_text.lower().strip(" ?!.")
    if visitor_name and lowered in ("what is my name", "who am i", "do you know my name"):
        reply = f"Your name is {visitor_name}."
        _history.append({"role": "user", "content": user_text})
        _history.append({"role": "assistant", "content": reply})
        return reply, "visitor_lookup"

    memory_answer = check_memory(user_text)
    if memory_answer:
        _history.append({"role": "user", "content": user_text})
        _history.append({"role": "assistant", "content": memory_answer})
        return memory_answer, "memory"

    print("🧠 Using LLM fallback")

    messages = [{"role": "system", "content": _build_system_prompt(visitor_name)}]
    messages.extend(list(_history))
    messages.append({"role": "user", "content": user_text})

    try:
        output = llm.create_chat_completion(
            messages=messages,
            max_tokens=60,
            temperature=0.4,
            top_p=0.85,
            repeat_penalty=1.12,
        )
        reply = output["choices"][0]["message"]["content"].strip()
    except Exception:
        full_prompt = (
            f"{_build_system_prompt(visitor_name)}\n\nUser: {user_text}\nIRIS:"
        )
        output = llm(
            full_prompt,
            max_tokens=50,
            temperature=0.4,
            top_p=0.85,
            repeat_penalty=1.12,
            stop=["User:", "IRIS:", "\n"],
        )
        reply = output["choices"][0]["text"].strip()

    reply = _trim_complete_sentence(reply.replace("IRIS:", "").strip())
    if not reply:
        reply = "I do not know that yet."

    _history.append({"role": "user", "content": user_text})
    _history.append({"role": "assistant", "content": reply})
    return reply, "llm"


def generate_reply(prompt, visitor_name=None):
    """Generate a concise reply from campus QA memory or local LLM fallback."""
    reply, _ = generate_reply_with_meta(prompt, visitor_name=visitor_name)
    return reply

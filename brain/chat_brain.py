"""Local Qwen2.5 / TinyLlama + QA memory + campus RAG reply generator with streaming."""

from collections import deque
import os
import sys

from llama_cpp import Llama

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from brain.memory import check_memory
from brain.rag import retrieve_context
from brain.translator import has_telugu, translate_text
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


def _build_system_prompt(visitor_name=None, campus_context="", language="en"):
    visitor_note = (
        f"The user's name is {visitor_name}. Address them naturally by name when helpful."
        if visitor_name and visitor_name not in ("No Face", "Unknown")
        else "You do not know the user's name unless they tell you."
    )
    lang_note = (
        "The user spoke in Telugu. Reply naturally in clear, polite Telugu script."
        if language == "te"
        else "Reply in 1 or 2 short, clear, complete English sentences with no bullet points or markdown."
    )
    context_note = (
        f"\n\nVerified campus information:\n{campus_context}"
        if campus_context
        else ""
    )
    return (
        "You are IRIS, a friendly campus assistant robot at Ideal Institute of Technology, Kakinada, "
        "built by CSE and ECE students. "
        f"{visitor_note} {lang_note} "
        "Use the verified campus information if relevant. "
        "Do not invent specific college dates, names, or facts not given; if unsure, say 'I do not know that yet.'"
        f"{context_note}"
    )


def _trim_complete_sentence(text: str, max_len: int = 240) -> str:
    if len(text) <= max_len:
        return text
    clipped = text[:max_len]
    for sep in (". ", "! ", "? ", "। "):
        idx = clipped.rfind(sep)
        if idx > 20:
            return clipped[: idx + 1].strip()
    return (clipped.rsplit(" ", 1)[0] or clipped).strip()


def generate_reply_with_meta(prompt, visitor_name=None, language="en", on_partial=None):
    """Generate a concise reply (streaming via on_partial if given) and return (reply_text, source)."""
    user_text = (prompt or "").strip()
    if not user_text:
        return "I did not catch that.", "empty"

    is_telugu = (language == "te") or has_telugu(user_text)
    query_en = translate_text(user_text, src="te", tgt="en") if is_telugu else user_text

    def _finalize(reply_en: str, src_tag: str):
        if is_telugu:
            reply_te = translate_text(reply_en, src="en", tgt="te")
            _history.append({"role": "user", "content": query_en})
            _history.append({"role": "assistant", "content": reply_en})
            return reply_te, f"{src_tag}_te"
        _history.append({"role": "user", "content": user_text})
        _history.append({"role": "assistant", "content": reply_en})
        return reply_en, src_tag

    lowered = query_en.lower().strip(" ?!.")
    if visitor_name and lowered in ("what is my name", "who am i", "do you know my name"):
        return _finalize(f"Your name is {visitor_name}.", "visitor_lookup")

    memory_answer = check_memory(query_en)
    if memory_answer:
        return _finalize(memory_answer, "memory")

    campus_context = retrieve_context(query_en, top_k=1)
    source = "rag_llm" if campus_context else "llm"
    print(f"🧠 Using {'RAG + LLM' if campus_context else 'LLM fallback'}")

    messages = [{"role": "system", "content": _build_system_prompt(visitor_name, campus_context, "en")}]
    messages.extend(list(_history))
    messages.append({"role": "user", "content": query_en})

    reply = ""
    try:
        # Stream directly to UI for English replies; Telugu translates the completed reply cleanly.
        if on_partial and not is_telugu:
            stream = llm.create_chat_completion(
                messages=messages,
                max_tokens=50,
                temperature=0.4,
                top_p=0.85,
                repeat_penalty=1.12,
                stream=True,
            )
            buf = []
            last_len = 0
            for chunk in stream:
                delta = chunk["choices"][0].get("delta", {}).get("content")
                if not delta:
                    continue
                buf.append(delta)
                partial = "".join(buf).replace("IRIS:", "").lstrip()
                if len(partial) - last_len >= 12:
                    last_len = len(partial)
                    on_partial(partial)
            reply = "".join(buf).strip()
        else:
            output = llm.create_chat_completion(
                messages=messages,
                max_tokens=50,
                temperature=0.4,
                top_p=0.85,
                repeat_penalty=1.12,
            )
            reply = output["choices"][0]["message"]["content"].strip()
    except Exception:
        full_prompt = (
            f"{_build_system_prompt(visitor_name, campus_context, 'en')}\n\nUser: {query_en}\nIRIS:"
        )
        output = llm(
            full_prompt,
            max_tokens=60,
            temperature=0.4,
            top_p=0.85,
            repeat_penalty=1.12,
            stop=["User:", "IRIS:", "\n"],
        )
        reply = output["choices"][0]["text"].strip()

    reply = _trim_complete_sentence(reply.replace("IRIS:", "").strip())
    if not reply:
        reply = "I do not know that yet."

    return _finalize(reply, source)


def generate_reply(prompt, visitor_name=None, language="en"):
    """Generate a concise reply from campus QA memory, RAG, or local LLM."""
    reply, _ = generate_reply_with_meta(prompt, visitor_name=visitor_name, language=language)
    return reply

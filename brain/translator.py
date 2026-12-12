"""Lightweight English <-> Telugu translation with multiple free fallback endpoints."""

import json
import urllib.parse
import urllib.request


def has_telugu(text: str) -> bool:
    """Return True if text contains Telugu Unicode characters (U+0C00-U+0C7F)."""
    return any("\u0c00" <= ch <= "\u0c7f" for ch in (text or ""))


def _translate_clients5(text: str, src: str, tgt: str) -> str:
    url = (
        "https://clients5.google.com/translate_a/t"
        f"?client=dict-chrome-ex&sl={urllib.parse.quote(src)}&tl={urllib.parse.quote(tgt)}"
        f"&q={urllib.parse.quote(text)}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=4) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if isinstance(data, list) and data:
        if isinstance(data[0], str):
            return data[0].strip()
        if isinstance(data[0], list) and data[0]:
            return str(data[0][0]).strip()
    return ""


def _translate_mymemory(text: str, src: str, tgt: str) -> str:
    pair = f"{src}|{tgt}"
    url = (
        "https://api.mymemory.translated.net/get"
        f"?q={urllib.parse.quote(text)}&langpair={urllib.parse.quote(pair)}"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    translated = (data.get("responseData") or {}).get("translatedText", "")
    return translated.strip()


def translate_text(text: str, src: str = "te", tgt: str = "en") -> str:
    """Translate text between Telugu and English, returning original text on failure."""
    raw = (text or "").strip()
    if not raw or src == tgt:
        return raw

    for fn in (_translate_clients5, _translate_mymemory):
        try:
            out = fn(raw, src, tgt)
            if out:
                return out
        except Exception:
            continue
    return raw

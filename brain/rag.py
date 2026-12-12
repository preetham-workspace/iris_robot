"""Lightweight local RAG retriever over brain/campus_info.md."""

import os
import re
import sys

from rapidfuzz import fuzz

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import CAMPUS_INFO_PATH

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "could", "do", "does",
    "for", "from", "give", "how", "i", "in", "is", "it", "me", "my", "of", "on",
    "or", "please", "say", "tell", "that", "the", "their", "there", "this", "to",
    "us", "what", "when", "where", "which", "who", "why", "will", "with", "you", "your",
}

_SYNONYMS = {
    "bus": "transport",
    "buses": "transport",
    "canteen": "amenities",
    "cafeteria": "amenities",
    "code": "eamcet",
    "contact": "phone",
    "course": "departments",
    "courses": "departments",
    "branches": "departments",
    "aiml": "cse",
    "ai": "cse",
    "ml": "cse",
    "csm": "cse",
    "eee": "electrical",
    "mech": "mechanical",
    "placement": "placements",
    "job": "placements",
    "jobs": "placements",
    "location": "address",
    "located": "address",
    "where": "address",
    "mail": "email",
    "number": "phone",
    "library": "facilities",
    "hostel": "facilities",
    "labs": "laboratories",
    "creator": "creators",
    "created": "creators",
    "made": "creators",
    "built": "creators",
}

_cached_mtime = None
_cached_sections = []


def _tokenize(text: str) -> set:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    tokens = set()
    for w in words:
        if w in _STOPWORDS or len(w) <= 1:
            continue
        tokens.add(w)
        if w in _SYNONYMS:
            tokens.add(_SYNONYMS[w])
    return tokens


def _load_sections():
    global _cached_mtime, _cached_sections
    if not os.path.exists(CAMPUS_INFO_PATH):
        _cached_sections = []
        return _cached_sections

    mtime = os.path.getmtime(CAMPUS_INFO_PATH)
    if _cached_mtime == mtime and _cached_sections:
        return _cached_sections

    with open(CAMPUS_INFO_PATH, "r", encoding="utf-8") as f:
        raw = f.read()

    sections = []
    title = None
    body_lines = []
    for line in raw.splitlines():
        if line.startswith("## "):
            if title and body_lines:
                body = "\n".join(body_lines).strip()
                sections.append({
                    "title": title,
                    "body": body,
                    "tokens": _tokenize(f"{title} {body}"),
                    "text_lower": f"{title}\n{body}".lower(),
                })
            title = line[3:].strip()
            body_lines = []
        elif title is not None:
            body_lines.append(line)

    if title and body_lines:
        body = "\n".join(body_lines).strip()
        sections.append({
            "title": title,
            "body": body,
            "tokens": _tokenize(f"{title} {body}"),
            "text_lower": f"{title}\n{body}".lower(),
        })

    _cached_mtime = mtime
    _cached_sections = sections
    return _cached_sections


def retrieve_context(query: str, top_k: int = 2) -> str:
    """Return the most relevant campus_info.md sections for a user query, or ''."""
    sections = _load_sections()
    if not sections or not query:
        return ""

    q_tokens = _tokenize(query)
    q_lower = query.lower().strip()
    if not q_tokens:
        return ""

    scored = []
    for sec in sections:
        overlap = len(q_tokens & sec["tokens"])
        title_overlap = len(q_tokens & _tokenize(sec["title"]))
        fuzzy = fuzz.partial_ratio(q_lower, sec["text_lower"]) / 100.0
        score = overlap * 2.0 + title_overlap * 2.5 + fuzzy
        if overlap >= 1 or fuzzy >= 0.72:
            scored.append((score, sec))

    scored.sort(key=lambda x: x[0], reverse=True)
    chosen = [f"[{s['title']}]\n{s['body']}" for _, s in scored[:top_k]]
    return "\n\n".join(chosen)

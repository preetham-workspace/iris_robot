"""Campus QA memory matcher avoiding short-substring false positives."""

import random
import re

from rapidfuzz import fuzz

from brain.qa_data import qa_data


def _score_pattern(user_text: str, pattern: str) -> float:
    """Compute similarity between user_text and a QA pattern safely."""
    pat = pattern.lower().strip()
    if not pat:
        return 0.0
    if user_text == pat:
        return 100.0

    token_score = fuzz.token_sort_ratio(user_text, pat)

    # Allow partial_ratio only for multi-word or substantial patterns,
    # and verify whole-word boundary when short so single words like "name"
    # do not hijack unrelated sentences such as "what is my name".
    if len(pat.split()) >= 2 and len(pat) >= 0.45 * len(user_text):
        partial_score = fuzz.partial_ratio(user_text, pat)
        return max(token_score, partial_score)

    if re.search(rf"\b{re.escape(pat)}\b", user_text) and len(pat) >= 0.6 * len(user_text):
        return max(token_score, 85.0)

    return float(token_score)


def check_memory(user_text):
    """Return a matching QA response if similarity exceeds 80, else None."""
    user_text = re.sub(r"[^\w\s]", " ", (user_text or "").lower())
    user_text = re.sub(r"\s+", " ", user_text).strip()
    if not user_text:
        return None

    best_score = 0.0
    best_responses = None

    for item in qa_data:
        for pattern in item["patterns"]:
            score = _score_pattern(user_text, pattern)
            if score > best_score:
                best_score = score
                best_responses = item["responses"]

    if best_score > 80 and best_responses:
        print(f"🧠 Memory matched: {best_score:.1f}")
        return random.choice(best_responses)

    return None

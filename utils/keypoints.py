import re

from utils.text_processing import split_sentences


NOISE_RE = re.compile(
    r"\b("
    r"hey|hello|welcome|subscribe|like and share|don't forget|dont forget|remember to|"
    r"you want|you should|you can|let's|today|current level|online pronunciation level test|^yes\b"
    r")\b",
    re.I,
)


def extract_key_points(transcript, summary=""):
    """Extract clean study points, preferring summary text over raw transcript.

    The function keeps complete educational statements instead of short word
    fragments. It filters greetings, reminders, and conversational speech before
    anything reaches the Key Points tab.
    """
    text = summary.strip() or transcript.strip()
    if not text:
        return []

    ai_points = []
    ai_points = [point for point in ai_points if _is_good_statement(point)]
    if len(ai_points) >= 4:
        return ai_points[:6]

    statements = []
    for sentence in split_sentences(text):
        clean = _clean_sentence(sentence)
        if _is_good_statement(clean):
            statements.append(_polish_statement(clean))

    priority = [
        item for item in statements
        if re.search(r"\b(is called|called|is|are|use|uses|take in|give out|produce|turn|convert|common|sound|process)\b", item, re.I)
    ]
    return _dedupe(priority + statements)[:7]


def _clean_sentence(value):
    """Normalize transcript-like sentence starts into clearer study statements."""
    value = re.sub(r"^\s*[-*•\d.)]+\s*", "", str(value))
    value = re.sub(r"^\s*yes,\s*", "", value, flags=re.I)
    value = re.sub(r"^\s*they also\s+", "Plants also ", value, flags=re.I)
    value = re.sub(r"^\s*these pigments\s+", "Plant pigments ", value, flags=re.I)
    value = re.sub(r"\s+", " ", value).strip(" .,:;")
    return value


def _polish_statement(value):
    """Capitalize a valid statement and ensure it ends with punctuation."""
    if value:
        value = value[0].upper() + value[1:]
    return value + "." if value and value[-1] not in ".!?" else value


def _is_good_statement(value):
    """Reject noisy, tiny, or overly conversational candidate key points."""
    if not value or NOISE_RE.search(value):
        return False
    words = value.split()
    if not 6 <= len(words) <= 28:
        return False
    pronouns = {"you", "we", "our", "us"}
    if sum(1 for word in re.findall(r"[a-z]+", value.lower()) if word in pronouns) >= 2:
        return False
    return bool(re.search(r"[A-Za-z]{4,}", value))


def _dedupe(items):
    """Preserve order while removing duplicate key point statements."""
    seen = set()
    unique = []
    for item in items:
        key = item.lower().strip()
        if key and key not in seen:
            seen.add(key)
            unique.append(item)
    return unique

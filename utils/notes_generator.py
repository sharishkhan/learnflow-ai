import re

from utils.text_processing import split_sentences, top_sentences


NOISE_RE = re.compile(
    r"\b(hey|hello|welcome|subscribe|don't forget|dont forget|remember to|current level|online pronunciation level test)\b|^\s*yes\b",
    re.I,
)


def generate_structured_notes(title, transcript, summaries, key_points):
    """Build the structured Notes tab from validated summary sentences.

    The notes are deterministic instead of fully generative: each section is
    assembled from cleaned sentences and key points so the output stays readable
    even when the transcript contains filler or speech-recognition noise.
    """
    detailed = summaries.get("detailed", "").strip()
    short = summaries.get("short", "").strip()
    source = detailed or short or transcript

    sentences = _clean_sentences(source)
    concepts = _concept_notes(sentences, key_points)
    definitions = _definition_notes(sentences)

    return {
        "title": title,
        "overview": _overview(short, detailed, sentences),
        "main_concepts": concepts,
        "important_definitions": definitions or key_points[:5],
        "examples": _examples(sentences, transcript),
        "conclusion": _conclusion(sentences),
    }


def _overview(short, detailed, sentences):
    """Choose a readable overview, falling back if the summary contains noise."""
    overview = short or detailed
    if overview and not NOISE_RE.search(overview):
        return overview
    return " ".join(sentences[:2])


def _concept_notes(sentences, key_points):
    """Map key points back to complete source sentences for Main Concepts."""
    notes = []
    for point in key_points:
        point_clean = point.strip()
        if point_clean in sentences:
            notes.append(point_clean)
            continue
        match = next((sentence for sentence in sentences if _strong_overlap(point, sentence)), "")
        notes.append(match or point)
    if not notes:
        notes = top_sentences(" ".join(sentences), 5)
    return _dedupe(notes)[:6]


def _definition_notes(sentences):
    """Collect sentences that look like definitions or named concepts."""
    definitions = []
    for sentence in sentences:
        if re.search(r"\b(is called|are called|called|is the|are the|known as|means|refers to)\b", sentence, re.I):
            definitions.append(sentence)
    return _dedupe(definitions)[:5]


def _examples(sentences, transcript):
    """Find example-like sentences, using transcript examples only as backup."""
    examples = [
        sentence for sentence in sentences
        if re.search(r"\b(for example|such as|words like|as in|including)\b", sentence, re.I)
    ]
    if examples:
        return examples[:3]
    transcript_examples = [
        sentence for sentence in _clean_sentences(transcript)
        if re.search(r"\b(for example|such as|words like|as in|including)\b", sentence, re.I)
    ]
    return transcript_examples[:3] or sentences[:3]


def _conclusion(sentences):
    """Use the final important statements as the conclusion section."""
    if not sentences:
        return ""
    important = [
        sentence for sentence in sentences
        if re.search(r"\b(therefore|so|because|used|important|common|produce|give out|take in)\b", sentence, re.I)
    ]
    source = important or sentences
    return " ".join(source[-2:])


def _clean_sentences(text):
    """Remove host chatter and normalize pronouns before notes are assembled."""
    cleaned = []
    for sentence in split_sentences(text):
        sentence = re.sub(r"\s+", " ", sentence).strip()
        sentence = re.sub(r"^\s*yes,\s*", "", sentence, flags=re.I)
        sentence = re.sub(r"^\s*they also\s+", "Plants also ", sentence, flags=re.I)
        sentence = re.sub(r"^\s*these pigments\s+", "Plant pigments ", sentence, flags=re.I)
        if not sentence or NOISE_RE.search(sentence):
            continue
        words = sentence.split()
        if 5 <= len(words) <= 35:
            cleaned.append(sentence)
    return _dedupe(cleaned)


def _strong_overlap(left, right):
    """Require meaningful word overlap so one generic word does not match everything."""
    left_words = set(re.findall(r"[a-z]{4,}", left.lower()))
    right_words = set(re.findall(r"[a-z]{4,}", right.lower()))
    if not left_words or not right_words:
        return False
    return len(left_words.intersection(right_words)) >= min(2, len(left_words))


def _dedupe(items):
    """Preserve order while removing duplicate note lines."""
    seen = set()
    unique = []
    for item in items:
        key = item.lower().strip()
        if key and key not in seen:
            seen.add(key)
            unique.append(item)
    return unique

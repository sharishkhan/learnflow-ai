import re


def split_sentences(text):
    text = " ".join((text or "").split())
    if not text:
        return []
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def chunk_text(text, max_words=430):
    sentences = split_sentences(text)
    chunks = []
    current = []
    count = 0
    for sentence in sentences:
        words = sentence.split()
        if current and count + len(words) > max_words:
            chunks.append(" ".join(current))
            current = []
            count = 0
        current.append(sentence)
        count += len(words)
    if current:
        chunks.append(" ".join(current))
    return chunks or [text[:3000]]


def top_sentences(text, limit=5):
    sentences = split_sentences(text)
    if len(sentences) <= limit:
        return sentences
    frequencies = {}
    stop = {"the", "and", "is", "to", "of", "a", "in", "that", "it", "for", "on", "with", "as", "this", "are"}
    for word in re.findall(r"[A-Za-z][A-Za-z'-]+", text.lower()):
        if word not in stop and len(word) > 3:
            frequencies[word] = frequencies.get(word, 0) + 1
    scored = []
    for index, sentence in enumerate(sentences):
        score = sum(frequencies.get(word.lower().strip(".,!?;:"), 0) for word in sentence.split())
        scored.append((score, index, sentence))
    best = sorted(scored, reverse=True)[:limit]
    return [sentence for _score, _index, sentence in sorted(best, key=lambda item: item[1])]

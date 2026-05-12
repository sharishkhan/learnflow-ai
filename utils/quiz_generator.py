import random
import re

from utils.text_processing import split_sentences


NOISE_RE = re.compile(
    r"\b("
    r"hey|hello|welcome|subscribe|like and share|don't forget|dont forget|remember to|"
    r"you want|you should|you can|let's|today|current level|online pronunciation level test|^yes\b"
    r")\b",
    re.I,
)

DEFAULT_OPTIONS = [
    "Carbon dioxide",
    "Oxygen",
    "Sunlight",
    "Water",
    "Glucose",
    "Stomata",
    "Chlorophyll",
    "Schwa sound",
    "British English",
    "North American English",
]


def generate_quiz(transcript, summary, key_points):
    """Generate reliable multiple-choice questions from validated summary facts.

    The quiz is intentionally rule-based. It only accepts patterns that produce
    stable answers, such as "called", "give out", "take in", and "produced".
    This avoids vague sentence-completion questions and random transcript
    fragments becoming answer options.
    """
    source_text = summary.strip() or transcript.strip()
    sentences = _clean_sentences(source_text)
    concepts = _concepts(key_points, source_text)
    questions = []

    for sentence in sentences:
        if len(questions) >= 5:
            break
        # Specific patterns run before the generic review fallback. The order
        # matters when one sentence contains multiple facts.
        for builder in (_called_question, _use_question, _give_out_question, _produce_question, _take_in_question, _sugar_question, _definition_question):
            question = builder(sentence, concepts, len(questions) + 1)
            if question and _valid_question(question) and _is_new_question(question, questions):
                questions.append(question)
                break

    for concept in concepts:
        if len(questions) >= 5:
            break
        question = _review_question(concept, concepts, len(questions) + 1)
        if _valid_question(question) and _is_new_question(question, questions):
            questions.append(question)

    return questions


def _called_question(sentence, concepts, seed):
    """Create questions for facts like 'tiny openings are called stomata'."""
    match = re.search(
        r"(?P<desc>.+?)\s+(is|are)?\s*called\s+"
        r"(?P<term>[A-Za-z][A-Za-z\s-]{2,35}?)(?:\s+(present|which|through|and|that)\b|$)",
        sentence,
        re.I,
    )
    if not match:
        return None
    answer = _clean_option(match.group("term"))
    desc = _clean_prompt(match.group("desc"))
    if not _good_option(answer) or not _good_prompt(desc):
        return None
    if "tiny openings" in desc.lower():
        prompt = "What are the tiny openings in plant leaves called?"
    elif "sound" in desc.lower():
        prompt = "What is this sound called?"
    else:
        prompt = f"What is {desc.lower()} called?"
    return _mcq(prompt, answer, concepts, f"The summary states that {desc.lower()} is called {answer}.", seed)


def _definition_question(sentence, concepts, seed):
    """Create a definition-style MCQ when the term and description are clean."""
    if re.search(r"\bcalled\b", sentence, re.I):
        return None
    match = re.search(r"(?P<term>[A-Za-z][A-Za-z\s-]{2,35})\s+(is|are|means|refers to)\s+(?P<desc>.+)", sentence, re.I)
    if not match:
        return None
    if re.match(r"(absorbed|used|given|taken|made)\b", match.group("desc"), re.I):
        return None
    answer = _best_concept(match.group("term"), concepts)
    desc = _clean_prompt(match.group("desc"))
    if not answer or not _good_prompt(desc):
        return None
    return _mcq(f"Which term is described as {desc.lower()}?", answer, concepts, f"{answer} is described as {desc}.", seed)


def _use_question(sentence, concepts, seed):
    """Create questions about materials or inputs used in a process."""
    help_match = re.search(r"\bwith the help of\s+(?P<items>.+)$", sentence, re.I)
    if help_match:
        answer = _clean_list_answer(help_match.group("items"))
        if _good_option(answer):
            return _mcq("What materials help plants make food?", answer, concepts, f"The summary says plants make food with the help of {answer}.", seed)

    match = re.search(r"\b(plants|leaves|roots|chlorophyll|pigments)\s+use[s]?\s+(?P<items>.+?)(\s+to\s+|\s+for\s+|$)", sentence, re.I)
    if not match:
        return None
    answer = _clean_option(match.group("items"))
    if answer.lower() in {"process", "this process"}:
        return None
    if not _good_option(answer):
        return None
    return _mcq("What do plants use in this process?", answer, concepts, f"The summary says plants use {answer}.", seed)


def _take_in_question(sentence, concepts, seed):
    """Create questions about what plants absorb or breathe in."""
    match = re.search(r"\b(take in|takes in|breathe in|breathes in|absorb|absorbs)\s+(?P<answer>carbon dioxide|water|sunlight|light energy|oxygen)", sentence, re.I)
    if not match:
        return None
    answer = _clean_option(match.group("answer"))
    return _mcq(f"What do plants {match.group(1).lower()}?", answer, concepts, f"The summary says plants {match.group(1).lower()} {answer}.", seed)


def _give_out_question(sentence, concepts, seed):
    """Create questions about outputs released by the subject."""
    match = re.search(r"\b(give out|gives out|release|releases|given out)\s+(?P<answer>oxygen|carbon dioxide|water|glucose|sugar)", sentence, re.I)
    if not match:
        return None
    answer = _clean_option(match.group("answer"))
    return _mcq("What do plants give out?", answer, concepts, f"The summary says plants give out {answer}.", seed)


def _produce_question(sentence, concepts, seed):
    """Create questions for process outputs such as sugar, glucose, or oxygen."""
    if "make their food" in sentence.lower() or "make food" in sentence.lower():
        return None
    match = re.search(r"\b(produce|produces|turn.+?into|make|makes)\s+(?P<answer>glucose and oxygen|sugar and oxygen|food|glucose|oxygen|sugar)", sentence, re.I)
    if not match:
        return None
    answer = _clean_option(match.group("answer"))
    return _mcq("What is produced in the process?", answer, concepts, f"The summary identifies {answer} as a product of the process.", seed)


def _sugar_question(sentence, concepts, seed):
    """Special-case common photosynthesis wording: sugar is used as food."""
    if not re.search(r"\bsugar\b", sentence, re.I) or not re.search(r"\bfood\b", sentence, re.I):
        return None
    return _mcq("What is used by plants as food?", "Sugar", concepts, "The summary says sugar is used by plants as food.", seed)


def _review_question(concept, concepts, seed):
    """Fallback question used when there are not enough pattern-based questions."""
    return _mcq(
        "Which of these is a key topic from the summary?",
        concept,
        concepts,
        f"{concept} is one of the main study points from the summary.",
        seed,
    )


def _mcq(question, answer, concepts, explanation, seed):
    """Build a four-option MCQ and shuffle options deterministically by seed."""
    answer = _clean_option(answer)
    options = [answer]
    for option in concepts + DEFAULT_OPTIONS:
        option = _clean_option(option)
        if _good_option(option) and option.lower() != answer.lower():
            options.append(option)
        if len(_dedupe(options)) >= 4:
            break
    options = _dedupe(options)[:4]
    random.Random(seed).shuffle(options)
    return {"question": question, "options": options, "answer": answer, "explanation": explanation}


def _clean_sentences(text):
    """Filter summary sentences before any quiz pattern sees them."""
    sentences = []
    for sentence in split_sentences(text):
        clean = re.sub(r"\s+", " ", sentence).strip(" .,:;")
        clean = re.sub(r"^\s*yes,\s*", "", clean, flags=re.I)
        clean = re.sub(r"^\s*they also\s+", "Plants also ", clean, flags=re.I)
        clean = re.sub(r"^\s*these pigments\s+", "Plant pigments ", clean, flags=re.I)
        if NOISE_RE.search(clean):
            continue
        words = clean.split()
        if 5 <= len(words) <= 34:
            sentences.append(clean)
    return _dedupe(sentences)


def _concepts(key_points, text):
    """Build the answer-option pool from known domain terms and key points."""
    options = []
    for point in key_points:
        options.extend(_concept_options_from_text(point))
    options.extend(_concept_options_from_text(text))
    return _dedupe([item for item in options if _good_option(item)])[:12]


def _concept_options_from_text(text):
    """Extract likely short concepts for distractor options."""
    found = []
    known = [
        "carbon dioxide", "oxygen", "sunlight", "water", "glucose", "sugar", "stomata",
        "chlorophyll", "photosynthesis", "schwa sound", "British English", "North American English",
        "long R sound", "short A sound", "syllable",
    ]
    lower = text.lower()
    for term in known:
        if term.lower() in lower:
            found.append(_clean_option(term))
    for phrase in re.findall(r"\b[A-Za-z][A-Za-z-]{3,}(?:\s+[A-Za-z][A-Za-z-]{3,}){0,2}\b", text):
        clean = _clean_option(phrase)
        if _good_option(clean):
            found.append(clean)
    return found


def _best_concept(raw, concepts):
    """Match a raw term from a sentence to the closest cleaned concept option."""
    raw = _clean_option(raw)
    raw_words = set(_words(raw))
    for concept in concepts:
        if raw.lower() == concept.lower() or raw_words.intersection(_words(concept)):
            return concept
    return raw if _good_option(raw) else ""


def _clean_option(value):
    """Normalize answer options and remove trailing clause fragments."""
    value = re.sub(r"\b(the|a|an|this|that|these|those|their|which|where|when|yes|also)\b", " ", str(value), flags=re.I)
    value = re.split(r"\b(present|through|which|that|and it|and they)\b", value, maxsplit=1, flags=re.I)[0]
    value = re.sub(r"[^A-Za-z0-9\s,-]", " ", value)
    value = re.sub(r"\s*,\s*", ", ", value)
    value = re.sub(r"\s+", " ", value).strip()
    return value[:1].upper() + value[1:] if value else ""


def _clean_list_answer(value):
    """Preserve readable list answers such as sunlight, water, and carbon dioxide."""
    lower = value.lower()
    known = []
    for term in ("sunlight", "water", "carbon dioxide", "glucose", "oxygen", "sugar"):
        if term in lower:
            known.append(term)
    if len(known) >= 2:
        if len(known) == 2:
            return f"{known[0].title()} and {known[1].title()}"
        return ", ".join(item.title() for item in known[:-1]) + f", and {known[-1].title()}"
    return _clean_option(value)


def _clean_prompt(value):
    value = re.sub(r"\s+", " ", str(value)).strip(" .,:;")
    return value


def _good_option(value):
    """Reject answer choices that are fragments, host chatter, or too long."""
    if not value or NOISE_RE.search(value):
        return False
    words = value.split()
    if not 1 <= len(words) <= 6:
        return False
    bad = {"hey", "dont", "forget", "yes", "also", "make", "makes", "called", "known", "with", "help", "take", "give"}
    if value.lower() in {"plants", "plant", "process", "this process", "make food", "food"}:
        return False
    return not all(word.lower() in bad for word in words)


def _good_prompt(value):
    if not value or NOISE_RE.search(value):
        return False
    return 2 <= len(value.split()) <= 18


def _valid_question(question):
    """Final safety check before a generated question is allowed into the UI."""
    if not question or NOISE_RE.search(question["question"]) or NOISE_RE.search(question["answer"]):
        return False
    return len(question["options"]) == 4 and question["answer"] in question["options"]


def _words(value):
    return set(re.findall(r"[a-z]{3,}", str(value).lower()))


def _dedupe(items):
    seen = set()
    unique = []
    for item in items:
        key = item.lower().strip()
        if key and key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def _is_new_question(question, questions):
    return question["question"].lower() not in {item["question"].lower() for item in questions}

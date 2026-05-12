from utils.fallback_summarizer import extractive_summary
from utils.text_processing import chunk_text


def summarize_transcript(transcript):
    """Return short, detailed, and bullet summaries for the dashboard.

    FLAN-T5 is attempted first for abstractive summarization. If the local model
    fails or is unavailable, the app falls back to extractive summarization so
    users still get study material instead of a hard failure.
    """
    if not transcript.strip():
        return {"short": "No transcript available.", "detailed": "", "bullets": []}

    try:
        detailed = _summarize_with_flan(transcript)
    except Exception:
        detailed = extractive_summary(transcript, sentence_count=8)

    short = extractive_summary(detailed, sentence_count=2)
    bullets = [line.strip("- ").strip() for line in extractive_summary(transcript, sentence_count=6).split(". ") if line.strip()]
    return {"short": short, "detailed": detailed, "bullets": bullets[:6]}


def _summarize_with_flan(transcript):
    """Summarize long transcripts in chunks to avoid model token limits."""
    from transformers import pipeline

    summarizer = pipeline("text2text-generation", model="google/flan-t5-small")
    partials = []
    for chunk in chunk_text(transcript):
        # Summarize each chunk independently, then merge chunk summaries for
        # longer videos so the final result reads like one coherent study summary.
        prompt = "Summarize these lecture notes clearly for a student:\n" + chunk
        result = summarizer(prompt, max_new_tokens=150, do_sample=False)[0]["generated_text"]
        partials.append(result.strip())
    merged = " ".join(partials)
    if len(partials) > 1:
        prompt = "Merge these partial summaries into one coherent study summary:\n" + merged
        merged = summarizer(prompt, max_new_tokens=220, do_sample=False)[0]["generated_text"].strip()
    return merged

from pathlib import Path


def transcribe_audio(audio_path):
    """Transcribe audio locally and return full text plus timestamped segments."""
    audio_path = Path(audio_path)
    if not audio_path.exists():
        raise RuntimeError("Transcript unavailable because the extracted audio file was not found.")

    try:
        # faster-whisper is preferred because CPU int8 inference is lighter for
        # normal laptops than the default openai-whisper path.
        return _transcribe_with_faster_whisper(audio_path)
    except ImportError:
        try:
            return _transcribe_with_openai_whisper(audio_path)
        except ImportError as exc:
            raise RuntimeError("Whisper is not installed. Install faster-whisper or openai-whisper for local transcription.") from exc


def _transcribe_with_faster_whisper(audio_path):
    """Run faster-whisper base on CPU and normalize its segment objects."""
    from faster_whisper import WhisperModel

    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, _info = model.transcribe(str(audio_path), beam_size=5)
    parsed = [{"start": float(s.start), "end": float(s.end), "text": s.text.strip()} for s in segments]
    return {"text": clean_transcript(" ".join(s["text"] for s in parsed)), "segments": parsed}


def _transcribe_with_openai_whisper(audio_path):
    """Fallback to openai-whisper when faster-whisper is not installed."""
    import whisper

    model = whisper.load_model("base")
    result = model.transcribe(str(audio_path), fp16=False)
    parsed = [
        {"start": float(s.get("start", 0)), "end": float(s.get("end", 0)), "text": s.get("text", "").strip()}
        for s in result.get("segments", [])
    ]
    return {"text": clean_transcript(result.get("text", "")), "segments": parsed}


def clean_transcript(text):
    """Collapse Whisper whitespace into a clean single transcript string."""
    return " ".join((text or "").replace("\n", " ").split()).strip()

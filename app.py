import os
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from flask import Flask, jsonify, render_template, request, send_file, url_for
from werkzeug.utils import secure_filename

from utils.audio_extractor import extract_audio
from utils.downloader import download_youtube_audio, is_youtube_url
from utils.keypoints import extract_key_points
from utils.notes_generator import generate_structured_notes
from utils.pdf_export import export_pdf, export_txt
from utils.quiz_generator import generate_quiz
from utils.summarizer import summarize_transcript
from utils.transcriber import transcribe_audio


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
TEMP_DIR = BASE_DIR / "temp"
ALLOWED_EXTENSIONS = {"mp4", "mov", "avi", "mkv"}

for directory in (UPLOAD_DIR, OUTPUT_DIR, TEMP_DIR):
    directory.mkdir(exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = UPLOAD_DIR


def allowed_file(filename):
    """Return True when an uploaded filename uses one of the supported video extensions."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def friendly_error(message, status=400):
    """Keep API errors user-facing instead of exposing Flask/Python tracebacks to the UI."""
    return jsonify({"ok": False, "error": message}), status


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_file(UPLOAD_DIR / filename)


@app.route("/api/process", methods=["POST"])
def process_video():
    """Run the full video-to-study-pack pipeline for one request.

    This route is the project orchestrator: it accepts either an upload or a
    YouTube URL, gets audio, transcribes it, summarizes it, builds learning
    outputs, exports notes, and returns one JSON payload for the dashboard.
    """
    job_id = uuid4().hex[:12]
    title = "Learning Session"
    source_type = request.form.get("source_type", "upload")
    youtube_url = request.form.get("youtube_url", "").strip()
    uploaded = request.files.get("video")

    try:
        if source_type == "youtube" or youtube_url:
            # YouTube playback stays embedded in the browser; the backend only
            # downloads audio because transcription does not need the full video.
            if not youtube_url or not is_youtube_url(youtube_url):
                return friendly_error("Please enter a valid YouTube link.")
            audio_path, meta = download_youtube_audio(youtube_url, TEMP_DIR, job_id)
            title = meta.get("title") or "YouTube Learning Session"
            video_url = youtube_url
            embed_url = meta.get("embed_url")
            player_type = "youtube"
        else:
            # Uploaded videos are saved so the HTML5 player can serve the same
            # file while moviepy extracts a temporary WAV for Whisper.
            if not uploaded or uploaded.filename == "":
                return friendly_error("Please choose a video file to upload.")
            if not allowed_file(uploaded.filename):
                return friendly_error("Unsupported video format. Please upload MP4, MOV, AVI, or MKV.")
            safe_name = secure_filename(uploaded.filename)
            title = Path(safe_name).stem.replace("_", " ").replace("-", " ").title()
            stored_name = f"{job_id}_{safe_name}"
            video_path = UPLOAD_DIR / stored_name
            uploaded.save(video_path)
            video_url = url_for("uploaded_file", filename=stored_name)
            embed_url = None
            player_type = "html5"
            audio_path = extract_audio(video_path, TEMP_DIR, job_id)

        transcript_result = transcribe_audio(audio_path)
        transcript = transcript_result["text"]
        segments = transcript_result["segments"]

        # Generate downstream study material from the summary first. Raw
        # transcripts often contain filler, repetitions, and speech-to-text noise.
        summaries = summarize_transcript(transcript)
        study_source = f"{summaries.get('short', '')}\n{summaries.get('detailed', '')}".strip()
        key_points = extract_key_points(transcript, study_source)
        notes = generate_structured_notes(title, transcript, summaries, key_points)
        quiz = generate_quiz(transcript, study_source, key_points)
        timestamps = build_timestamp_sections(segments, key_points)

        payload = {
            # One response powers every dashboard tab and both download buttons.
            "ok": True,
            "app_version": "2026.05.12-validated-learning-outputs",
            "job_id": job_id,
            "title": title,
            "created_at": datetime.utcnow().isoformat() + "Z",
            "player": {
                "type": player_type,
                "video_url": video_url,
                "embed_url": embed_url,
            },
            "transcript": transcript,
            "segments": segments,
            "summary": summaries,
            "key_points": key_points,
            "notes": notes,
            "timestamps": timestamps,
            "quiz": quiz,
        }
        export_txt(payload, OUTPUT_DIR / f"{job_id}_notes.txt")
        export_pdf(payload, OUTPUT_DIR / f"{job_id}_notes.pdf")
        return jsonify(payload)
    except RuntimeError as exc:
        app.logger.exception("Processing failed")
        return friendly_error(str(exc), 422)
    except Exception:
        app.logger.exception("Unexpected processing failure")
        return friendly_error("AI processing failed. Please try a shorter video or verify your local AI setup.", 500)


@app.route("/api/download/<job_id>/<filetype>")
def download_notes(job_id, filetype):
    """Serve already-generated notes files for dashboard downloads."""
    if filetype not in {"pdf", "txt"}:
        return friendly_error("Unsupported download format.")
    path = OUTPUT_DIR / f"{job_id}_notes.{filetype}"
    if not path.exists():
        return friendly_error("Generated notes are no longer available.", 404)
    mimetype = "application/pdf" if filetype == "pdf" else "text/plain"
    return send_file(path, as_attachment=True, download_name=f"study-notes.{filetype}", mimetype=mimetype)


def build_timestamp_sections(segments, key_points):
    """Turn many Whisper segments into a short clickable chapter list."""
    if not segments:
        return [{"time": 0, "label": "Introduction", "display": "0:00"}]

    sections = []
    stride = max(1, len(segments) // 8)
    labels = key_points or ["Introduction", "Core concept", "Example", "Review"]
    for idx, segment in enumerate(segments[::stride][:10]):
        label = labels[idx % len(labels)]
        seconds = int(segment.get("start", 0))
        sections.append({"time": seconds, "label": label, "display": format_time(seconds)})

    if sections[0]["time"] != 0:
        sections.insert(0, {"time": 0, "label": "Introduction", "display": "0:00"})
    return sections


def format_time(seconds):
    """Convert seconds into a display timestamp such as 2:15 or 1:03:42."""
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


if __name__ == "__main__":
    app.run(debug=True)

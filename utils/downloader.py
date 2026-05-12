import re
from pathlib import Path
from urllib.parse import parse_qs, urlparse


YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}


def is_youtube_url(url):
    """Validate that a submitted URL belongs to a supported YouTube host."""
    try:
        host = urlparse(url).netloc.lower()
        return any(host == allowed or host.endswith(f".{allowed}") for allowed in YOUTUBE_HOSTS)
    except Exception:
        return False


def youtube_embed_url(url):
    """Convert a YouTube watch/short/youtu.be URL into an embeddable iframe URL."""
    parsed = urlparse(url)
    video_id = ""
    if parsed.netloc.lower().endswith("youtu.be"):
        video_id = parsed.path.strip("/")
    else:
        video_id = parse_qs(parsed.query).get("v", [""])[0]
        if not video_id and "/shorts/" in parsed.path:
            video_id = parsed.path.split("/shorts/")[-1].split("/")[0]
    if re.match(r"^[A-Za-z0-9_-]{8,}$", video_id):
        return f"https://www.youtube.com/embed/{video_id}?enablejsapi=1"
    return None


def download_youtube_audio(url, temp_dir, job_id):
    """Download only YouTube audio for transcription.

    The browser embeds the original YouTube video for playback, so the backend
    does not need a full video file. Audio-only downloads are faster and avoid
    many video format merge failures.
    """
    try:
        from yt_dlp import YoutubeDL
    except ImportError as exc:
        raise RuntimeError("yt-dlp is not installed. Install requirements.txt to process YouTube links.") from exc

    temp_dir = Path(temp_dir)
    output_template = str(temp_dir / f"{job_id}_youtube_audio.%(ext)s")
    options = {
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "retries": 2,
        "fragment_retries": 2,
    }
    try:
        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            path = Path(ydl.prepare_filename(info))
            # yt-dlp may pick an extension that differs from the template, so
            # search for the generated file if the prepared path is not present.
            if not path.exists():
                matches = sorted(temp_dir.glob(f"{job_id}_youtube_audio.*"))
                if matches:
                    path = matches[0]
            if not path.exists():
                raise RuntimeError("Downloaded YouTube audio file was not found.")
            return path, {"title": info.get("title"), "embed_url": youtube_embed_url(url)}
    except Exception as exc:
        raise RuntimeError(
            "YouTube download failed. Check the link, update yt-dlp, or try a shorter public video."
        ) from exc


def download_youtube_media(url, upload_dir, job_id):
    """Backward-compatible wrapper for older imports that expected media download."""
    return download_youtube_audio(url, upload_dir, job_id)

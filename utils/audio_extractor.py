from pathlib import Path


def extract_audio(video_path, temp_dir, job_id):
    """Extract 16 kHz WAV audio from an uploaded video for Whisper transcription."""
    video_path = Path(video_path)
    temp_dir = Path(temp_dir)
    audio_path = temp_dir / f"{job_id}_audio.wav"

    try:
        from moviepy.editor import VideoFileClip
    except ImportError as exc:
        raise RuntimeError("moviepy is not installed. Install requirements.txt to extract audio.") from exc

    try:
        with VideoFileClip(str(video_path)) as clip:
            if clip.audio is None:
                raise RuntimeError("Transcript unavailable because this video has no audio track.")
            # Whisper works well with 16 kHz PCM WAV, and this keeps temporary
            # audio predictable across MP4, MOV, AVI, and MKV uploads.
            clip.audio.write_audiofile(str(audio_path), fps=16000, nbytes=2, codec="pcm_s16le", verbose=False, logger=None)
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError("Audio extraction failed. Please try a different video file.") from exc

    return audio_path

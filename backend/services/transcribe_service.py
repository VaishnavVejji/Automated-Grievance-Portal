"""
transcribe_service.py — Whisper-based audio transcription.
Uses imageio-ffmpeg to ensure ffmpeg is always available (no system install needed).
"""
import os
import tempfile
import whisper

# ── Ensure ffmpeg bundled by imageio-ffmpeg is on PATH ───────
try:
    import imageio_ffmpeg
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    ffmpeg_dir = os.path.dirname(ffmpeg_exe)
    if ffmpeg_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ.get("PATH", "")
    print(f"ffmpeg ready → {ffmpeg_exe}")
except Exception as e:
    print(f"⚠ imageio-ffmpeg not available: {e} — Whisper may fail on webm/mp3")

# Load Whisper base model once at startup (~74MB, fast on CPU)
_model = whisper.load_model("base")
print("Whisper model loaded (base).")


def transcribe_audio(audio_bytes: bytes, suffix: str = ".webm") -> str:
    """
    Write audio_bytes to a temp file, run Whisper, return transcript.
    Uses mkstemp to avoid Windows file-locking issues.
    """
    fd, tmp_path = tempfile.mkstemp(suffix=suffix)
    try:
        os.write(fd, audio_bytes)
        os.close(fd)
        result = _model.transcribe(tmp_path, fp16=False)
        return result["text"].strip()
    except Exception as e:
        try:
            os.close(fd)
        except Exception:
            pass
        raise RuntimeError(f"Whisper transcription failed: {e}")
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


def transcribe_file(file_path: str) -> str:
    """
    Transcribe an already-saved audio file by path.
    Auto-detects language and transcribes in the original spoken language
    (task='transcribe' ensures it never translates to English).
    """
    try:
        result = _model.transcribe(file_path, fp16=False, task="transcribe")
        lang = result.get("language", "unknown")
        text = result["text"].strip()
        print(f"[Whisper] Detected language: {lang} | Transcript: {text[:80]}")
        return text
    except Exception as e:
        raise RuntimeError(f"Whisper transcription failed: {e}")

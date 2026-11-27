import json
from contextlib import suppress
import math
import subprocess
import wave
from pathlib import Path

from sqlalchemy.engine import Engine
from sqlmodel import Session

from app.config import Settings
from app.models import AudioChunk, Job

FORMATS = {
    ".mp3": "mp3", ".wav": "wav", ".m4a": "mov", ".mp4": "mov",
    ".webm": "matroska", ".mkv": "matroska",
}
RATE = 16000


class MediaError(Exception):
    """A short error that can be displayed without exposing private paths."""


class InvalidMedia(MediaError):
    pass


def run_tool(args: list[str], timeout: int):
    try:
        return subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=timeout, check=True)
    except FileNotFoundError:
        raise MediaError(f"Install {args[0]} and restart the backend.") from None
    except subprocess.TimeoutExpired:
        raise MediaError(f"{args[0]} timed out while reading the recording.") from None
    except subprocess.CalledProcessError:
        raise InvalidMedia("The recording could not be read. Check the file type and audio track.") from None


def input_options():
    # Only accept self-contained local media containers.
    return ["-protocol_whitelist", "file", "-format_whitelist",
            "wav,mp3,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm"]


def validate_recording(source: Path):
    result = run_tool(["ffprobe", "-v", "error", *input_options(), "-show_entries",
                       "format=format_name:stream=codec_type", "-of", "json", str(source)], 30)
    info = json.loads(result.stdout)
    formats = info.get("format", {}).get("format_name", "").split(",")
    if FORMATS[source.suffix] not in formats:
        raise InvalidMedia("The file contents do not match the filename extension.")
    if not any(s["codec_type"] == "audio" for s in info.get("streams", [])):
        raise InvalidMedia("This recording has no audio track.")


def update_progress(db: Session, job: Job, step: str, percent: int):
    job.step = step
    job.percent = percent
    db.add(job)
    db.commit()


def chunk_ranges(frames: int, seconds: int, overlap: int):
    # Work in samples so overlaps never accumulate rounding errors.
    start = 0
    while start < frames:
        end = min(start + seconds * RATE, frames)
        yield start, end
        if end == frames:
            break
        start = end - overlap * RATE


def process_media(engine: Engine, settings: Settings, job_id: str):
    with Session(engine, expire_on_commit=False) as db:
        job = db.get(Job, job_id)
        if job is None or job.status != "queued":
            return
        source = settings.upload_dir / job.source_path
        audio = source.with_name("audio.wav")
        chunks = []
        try:
            job.status = "processing"
            update_progress(db, job, "Extracting mono audio", 10)
            run_tool(["ffmpeg", "-v", "error", "-nostdin", "-y", "-xerror", *input_options(),
                      "-i", str(source), "-map", "0:a:0", "-vn", "-ac", "1", "-ar",
                      str(RATE), "-c:a", "pcm_s16le", str(audio)], 7200)
            with wave.open(str(audio), "rb") as wav:
                frames = wav.getnframes()
            if frames == 0:
                raise InvalidMedia("The audio track is empty.")

            update_progress(db, job, "Splitting audio", 60)
            ranges = list(chunk_ranges(frames, settings.chunk_seconds, settings.overlap_seconds))
            for index, (start, end) in enumerate(ranges):
                path = audio
                if len(ranges) > 1:
                    path = source.with_name(f"chunk-{index:04d}.wav")
                    run_tool(["ffmpeg", "-v", "error", "-nostdin", "-y", "-ss", str(start / RATE),
                              "-i", str(audio), "-t", str((end - start) / RATE),
                              "-c:a", "pcm_s16le", str(path)], 600)
                chunks.append(AudioChunk(job_id=job_id, number=index, start_seconds=start / RATE,
                                         end_seconds=end / RATE, path=path.relative_to(settings.upload_dir).as_posix()))
                update_progress(db, job, f"Preparing chunk {index + 1} of {len(ranges)}",
                                60 + math.floor(35 * (index + 1) / len(ranges)))

            # Publish chunk records and the terminal state together.
            db.add_all(chunks)
            job.duration_seconds = frames / RATE
            job.audio_path = audio.relative_to(settings.upload_dir).as_posix()
            job.chunk_count = len(chunks)
            job.status = "done"
            update_progress(db, job, "Media ready", 100)
        except Exception as exc:
            db.rollback()
            job.status = "failed"
            job.error = str(exc) if isinstance(exc, MediaError) else "Media processing failed. Check free disk space and retry."
            # Keep the source for retry. The server generated every output name.
            with suppress(OSError):
                audio.unlink(missing_ok=True)
                for path in source.parent.glob("chunk-*.wav"):
                    path.unlink(missing_ok=True)
            update_progress(db, job, "Processing failed", job.percent)

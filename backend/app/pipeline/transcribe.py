import unicodedata
from collections import Counter
from threading import Lock

from sqlmodel import Session, select

from app.ai.client import AIError
from app.ai.stt import Segment, segments, transcribe_chunk
from app.models import AudioChunk, Lecture, Transcript, TranscribedChunk, YouTubeSource

# The local API runs one process. Identical sources share a cache even during simultaneous requests.
cache_locks = [Lock() for _ in range(32)]


def words(text):
    return ["".join(c for c in word.casefold() if not unicodedata.category(c).startswith("P"))
            for word in text.split()]


def merge_chunk(output: list[Segment], incoming: list[Segment], start: float,
                end: float | None, previous_end: float):
    rows = []
    for item in sorted(incoming, key=lambda s: s.start_time):
        stop = item.end_time + start
        if end is not None:
            stop = min(stop, end)
        if item.start_time + start < stop:
            rows.append(item.model_copy(update={"start_time": item.start_time + start, "end_time": stop}))

    # Compare only the shared time window. Keep deliberate repetitions elsewhere.
    left = [(word, s.speaker) for s in output if s.end_time > start for word in words(s.text)]
    right = [(word, s.speaker) for s in rows if s.start_time < previous_end for word in words(s.text)]
    skip = 0
    for size in range(min(len(left), len(right)), 0, -1):
        if [w for w, _ in left[-size:]] == [w for w, _ in right[:size]]:
            skip = size
            break
    votes = Counter((a[1], b[1]) for a, b in zip(right[:skip], left[-skip:]))
    labels = {}
    for (new, old), _ in votes.most_common():
        if new not in labels and old not in labels.values():
            labels[new] = old
    # A swap in the overlap must not collapse two distinct speaker IDs.
    for name in dict.fromkeys(row.speaker for row in rows):
        if name not in labels:
            spare = [key for key in labels if key not in labels.values()]
            labels[name] = spare[0] if name in labels.values() and spare else name

    for row in rows:
        tokens = row.text.split()
        drop = min(skip, len(tokens))
        skip -= drop
        if drop == len(tokens):
            continue
        if drop:
            row.text = " ".join(tokens[drop:])
            if output:
                row.start_time = min(max(row.start_time, output[-1].end_time), row.end_time)
                if row.start_time == row.end_time:
                    row.start_time = max(start, row.end_time - 0.01)
        row.speaker = labels[row.speaker]
        output.append(row)
    output.sort(key=lambda s: s.start_time)


def source_windows(db, lecture, settings, video_duration):
    link = db.get(YouTubeSource, lecture.job_id)
    if link:
        whole = (lecture.job_id, lecture.language, settings.stt_model.strip(), "video")
        if not video_duration or db.get(TranscribedChunk, whole):
            yield "video", link.url, 0.0, None, None
            return
        start = 0.0
        while start < video_duration:
            end = min(start + settings.chunk_seconds, video_duration)
            yield f"video/{start}/{end}", link.url, start, end, (start, end)
            if end == video_duration:
                break
            start = end - settings.overlap_seconds
    else:
        chunks = db.exec(select(AudioChunk).where(AudioChunk.job_id == lecture.job_id)
                         .order_by(AudioChunk.number)).all()
        if not chunks:
            raise AIError("Audio chunks are missing. Prepare the recording again.")
        for chunk in chunks:
            yield str(chunk.number), settings.upload_dir / chunk.path, chunk.start_seconds, chunk.end_seconds, None


def generate(engine, settings, lecture_id: str, video_duration: float | None):
    with Session(engine, expire_on_commit=False) as db:
        lecture = db.get(Lecture, lecture_id)
        item = db.get(Transcript, lecture_id)
        merged = []
        previous_end = 0.0
        try:
            for window, source, start, end, clip in source_windows(db, lecture, settings, video_duration):
                key = (lecture.job_id, lecture.language, settings.stt_model.strip(), window)
                with cache_locks[hash(key) % len(cache_locks)]:
                    cached = db.get(TranscribedChunk, key)
                    if cached:
                        rows = segments.validate_json(cached.segments_json)
                    else:
                        rows = transcribe_chunk(settings, source, lecture.language, merged, clip)
                        db.add(TranscribedChunk(job_id=key[0], language=key[1], model=key[2],
                                                window=window, segments_json=segments.dump_json(rows).decode()))
                        db.commit()
                merge_chunk(merged, rows, start, end, previous_end)
                previous_end = end or 0.0
            item.segments_json = segments.dump_json(merged).decode()
            item.status = "ready"
            item.revision += 1
        except Exception as exc:
            db.rollback()
            item.status = "failed"
            item.error = str(exc) if isinstance(exc, AIError) else (
                "Transcription failed. Check Gemini model access, quota, and the source media, then retry."
            )
        db.commit()

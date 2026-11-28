import hashlib
import json
import re
import wave
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

from app.ai.client import AIError
from app.ai.tts import synthesize

CHUNK_SIZE = 1600
part_locks = [Lock() for _ in range(32)]


def readings(sections):
    result = []
    for index, section in enumerate(sections):
        lines = list(section["points"])
        for item in section["actions"]:
            lines.append(f'{item["task"]}. Owner: {item["owner"]}. Deadline: {item["deadline"]}.')
        for slide in section.get("slides", []):
            reading = slide["reading"]
            lines.extend([reading["title"], reading["text"], *reading["bullets"], reading["visual"], *reading["formulas"]])
        if not any(line.strip() for line in lines):
            continue
        text = "\n".join(line.strip() for line in [section["title"], *lines] if line.strip())
        text = re.sub(r"\[([^\]\n]+)\]\(https?://[^)\n]+\)", r"\1", text)
        text = text.replace("**", "").replace("`", "")
        result.append({"index": index, "title": section["title"], "category": section["category"],
                       "text": text, "version": hashlib.sha256(text.encode()).hexdigest()})
    return result


def chunks(text):
    while len(text) > CHUNK_SIZE:
        part = text[:CHUNK_SIZE]
        cut = max(part.rfind("\n"), part.rfind(". "), part.rfind("। "))
        if cut < CHUNK_SIZE // 2:
            cut = part.rfind(" ")
        cut = cut + 1 if cut >= 0 else CHUNK_SIZE
        yield text[:cut].strip()
        text = text[cut:].lstrip()
    if text:
        yield text


def cache_path(folder, model, voice, text, kind):
    key = json.dumps(["listen-v1", kind, model, voice, text], ensure_ascii=False).encode()
    return folder / (hashlib.sha256(key).hexdigest() + ".wav")


def cached_part(settings, folder, voice, text):
    path = cache_path(folder, settings.tts_model.strip(), voice, text, "part")
    # Concurrent requests for the same chunk share a single provider call in this local API.
    with part_locks[int(path.stem[:2], 16) % len(part_locks)]:
        if path.is_file():
            return path
        data = synthesize(settings, text, voice)
        with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as temp:
            pending = Path(temp.name)
        try:
            pending.write_bytes(data)
            pending.replace(path)
        finally:
            pending.unlink(missing_ok=True)
    return path


def narration(settings, voice, text, lecture_id=None):
    folder = settings.upload_dir / "narration"
    if lecture_id:
        folder = folder / lecture_id
    folder.mkdir(parents=True, exist_ok=True)
    pieces = list(chunks(text))
    if len(pieces) == 1:
        return cached_part(settings, folder, voice, pieces[0])
    path = cache_path(folder, settings.tts_model.strip(), voice, text, "joined")
    if path.is_file():
        return path
    parts = [cached_part(settings, folder, voice, piece) for piece in pieces]
    with NamedTemporaryFile(dir=folder, suffix=".tmp", delete=False) as temp:
        pending = Path(temp.name)
    try:
        with wave.open(str(pending), "wb") as output:
            for index, source in enumerate(parts):
                with wave.open(str(source), "rb") as audio:
                    params = audio.getparams()
                    if index == 0:
                        output.setparams(params)
                    elif output.getparams()[:3] != params[:3]:
                        raise AIError("The generated audio chunks have incompatible formats.")
                    output.writeframes(audio.readframes(params.nframes))
        with part_locks[int(path.stem[:2], 16) % len(part_locks)]:
            if not path.is_file():
                pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)
    return path

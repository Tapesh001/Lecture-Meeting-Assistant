import hashlib
import json
from threading import Lock

from sqlmodel import Session

from app.ai.client import AIError
from app.ai.notes import GROUPS, compose, summarize
from app.models import Notebook, NoteCache

# Bound the amount of evidence per call, including JSON and non-English text.
CHUNK_CHARS = 24000
cache_locks = [Lock() for _ in range(32)]


def packed(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def batches(records):
    group, size = [], 2
    for record in records:
        length = len(packed(record)) + 1
        if group and size + length > CHUNK_CHARS:
            yield group
            group, size = [], 2
        group.append(record)
        size += length
    if group:
        yield group


def transcript_evidence(rows):
    for number, row in enumerate(rows, start=1):
        # Edited transcript lines can be longer than one prompt. Keep their citation on each part.
        text = row["text"]
        width = CHUNK_CHARS // 8
        for start in range(0, len(text), width):
            yield {"line": number, "speaker": row["speaker"], "text": text[start:start + width]}


def cached(engine, key, build):
    digest = hashlib.sha256(packed(key).encode()).hexdigest()
    with cache_locks[int(digest[:2], 16) % len(cache_locks)]:
        with Session(engine) as db:
            hit = db.get(NoteCache, digest)
            if hit:
                return json.loads(hit.result)
        result = build()
        with Session(engine) as db:
            db.add(NoteCache(digest=digest, result=packed(result)))
            db.commit()
        return result


def evidence_for_notes(engine, settings, kind, rows):
    groups = list(batches(transcript_evidence(rows)))
    while len(groups) > 1:
        facts = []
        for group in groups:
            def map_group():
                allowed = {item["line"] for item in group}
                result = summarize(settings, kind, group)
                if any(f.line not in allowed for f in result):
                    raise AIError("A chunk summary cited a missing source line. Please retry.")
                return [f.model_dump() for f in result]
            facts.extend(cached(engine, ["map-v1", settings.fast_model, kind, group], map_group))
        # Each digest has at most 12 short facts. Also condense very long collections of digests.
        reduced = list(batches(facts))
        if len(reduced) >= len(groups):
            raise AIError("The chunk summaries were too long to combine. Please retry generation.")
        groups = reduced
    return groups[0]


def validate_section(section):
    if section.category == "summary" and not 3 <= len(section.points) <= 5:
        raise ValueError("The TL;DR needs 3 to 5 lines.")
    if (section.category != "actions" and section.actions) or (section.category == "actions" and section.points):
        raise ValueError("Action items must use the task, owner and deadline fields.")


def generate(engine, settings, lecture_id, kind, transcript_revision, rows, previous, index):
    target = previous[index] if index is not None else None
    try:
        if not settings.llm_model.strip():
            raise AIError("Set LLM_MODEL in the project .env and restart the backend.")
        evidence = evidence_for_notes(engine, settings, kind, rows)

        def make_sections():
            result = compose(settings, kind, evidence, target)
            allowed_lines = {record["line"] for record in evidence}
            expected = {target["category"]} if target else set(GROUPS[kind])
            if {s.category for s in result} != expected or (target and len(result) != 1):
                raise AIError("Gemini missed a required note section. Please retry.")
            for section in result:
                if section.line not in allowed_lines:
                    raise AIError("A note cited a missing source line. Please retry.")
                try:
                    validate_section(section)
                except ValueError as exc:
                    raise AIError(str(exc)) from None
            order = list(GROUPS[kind])
            return [s.model_dump() for s in sorted(result, key=lambda s: (order.index(s.category), s.line))]

        if target:
            # Regeneration explicitly asks for a fresh answer. Preserve every other section.
            content = make_sections()
        else:
            content = cached(engine, ["compose-v1", settings.llm_model, kind, evidence], make_sections)
        fresh = [dict(section, source_revision=transcript_revision) for section in content]
        updated = previous[:index] + fresh + previous[index + 1:] if target else fresh
        problem = None
    except Exception as exc:
        updated = None
        problem = str(exc) if isinstance(exc, AIError) else "Could not generate notes. Check model access and retry."

    with Session(engine) as db:
        book = db.get(Notebook, lecture_id)
        if updated is not None:
            book.sections_json = packed(updated)
            book.revision += 1
        book.status = "failed" if problem else "ready"
        book.error = problem
        db.commit()

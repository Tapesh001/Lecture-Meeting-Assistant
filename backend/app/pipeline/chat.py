import hashlib
import json
import math
from dataclasses import dataclass

from sqlalchemy.dialects.sqlite import insert
from sqlmodel import Session, select

from app.ai.chat import answer, embed, general_explanation
from app.ai.client import AIError
from app.models import ChatEmbedding, ChatTurn, Notebook, Slide, SlideSource, Transcript

MAX_CHARS = 1200
TOP_MATCHES = 6


@dataclass
class Passage:
    label: str
    parts: list[tuple[float | None, str]]
    slide_id: str | None = None

    @property
    def text(self):
        return "\n".join(part for _, part in self.parts)

    def citation(self, quote):
        # Match the quote against the retrieved text and resolve its timestamp locally.
        normalized = [" ".join(part.split()) for _, part in self.parts]
        offset = " ".join(normalized).find(" ".join(quote.split()))
        if offset < 0 or not quote.strip():
            raise AIError("The answer cited text outside its source. Please retry.")
        for (seconds, _), part in zip(self.parts, normalized):
            if offset < len(part):
                return {"label": self.label, "seconds": seconds, "slide_id": self.slide_id, "quote": quote}
            offset -= len(part) + 1
        raise AIError("Could not resolve the citation. Please retry.")


def split_text(text):
    text = text.strip()
    while len(text) > MAX_CHARS:
        boundary = text.rfind(" ", MAX_CHARS // 2, MAX_CHARS)
        cut = boundary if boundary > 0 else MAX_CHARS
        yield text[:cut]
        text = text[cut:].lstrip()
    if text:
        yield text


def current_passages(db, lecture_id):
    transcript = db.get(Transcript, lecture_id)
    rows = json.loads(transcript.segments_json) if transcript and transcript.status == "ready" else []
    docs, group = [], []
    length = 0
    for row in rows:
        seconds = row["start_time"]
        for part in split_text(row["speaker"] + ": " + row["text"]):
            if group and (length + len(part) + 1 > MAX_CHARS or seconds - group[0][0] >= 45):
                docs.append(Passage("Transcript", group))
                group, length = [], 0
            group.append((seconds, part))
            length += len(part) + 1
    if group:
        docs.append(Passage("Transcript", group))

    book = db.get(Notebook, lecture_id)
    for section in json.loads(book.sections_json) if book else []:
        line = section["line"] - 1
        seconds = rows[line]["start_time"] if 0 <= line < len(rows) else None
        body = [*section["points"], *[" · ".join([a["task"], a["owner"], a["deadline"]]) for a in section["actions"]]]
        for part in split_text("\n".join(body)):
            docs.append(Passage("Notes · " + section["title"], [(seconds, part)]))

    frames = db.exec(select(Slide, SlideSource.name).join(SlideSource).where(
        SlideSource.lecture_id == lecture_id, Slide.analysis.is_not(None)).order_by(Slide.source_id, Slide.number))
    for frame, name in frames:
        reading = json.loads(frame.analysis)
        body = [reading["title"], reading["text"], *reading["bullets"], reading["visual"], *reading["formulas"]]
        for part in split_text("\n".join(p for p in body if p)):
            docs.append(Passage(f"{name} · slide {frame.number}", [(frame.seconds, part)], frame.id))
    return docs


def top_matches(engine, settings, docs, question, history):
    model = settings.embedding_model.strip()
    texts = [f"title: {doc.label} | text: {doc.text}" for doc in docs]
    keys = [hashlib.sha256((model + "\0" + text).encode()).hexdigest() for text in texts]
    unique = dict(zip(keys, texts))
    vectors = {}
    # Cache only content vectors. Each retrieval ranks the current lecture's current passages.
    all_keys = list(unique)
    for start in range(0, len(all_keys), 64):
        batch = all_keys[start:start + 64]
        with Session(engine) as db:
            for hit in db.exec(select(ChatEmbedding).where(ChatEmbedding.digest.in_(batch))):
                vectors[hit.digest] = json.loads(hit.vector_json)
        missing = [key for key in batch if key not in vectors]
        if missing:
            # Group small embedding requests so retries can reuse earlier successful batches.
            for at in range(0, len(missing), 16):
                pending = missing[at:at + 16]
                generated = embed(settings, [unique[k] for k in pending])
                with Session(engine) as db:
                    for k, vector in zip(pending, generated, strict=True):
                        db.execute(insert(ChatEmbedding).values(digest=k, vector_json=json.dumps(vector))
                                   .on_conflict_do_nothing(index_elements=["digest"]))
                        vectors[k] = vector
                    db.commit()
    queries = ["task: search result | query: " + question]
    if history:
        context = history[-1]
        queries.append(queries[0] + "\nPrior exchange: " + context["question"][:300] + " " + context["answer"][:400])
    query_vectors = embed(settings, queries)

    def score(i):
        vector = vectors[keys[i]]
        if any(len(q) != len(vector) for q in query_vectors):
            raise AIError("Query and source embedding dimensions differ. Check EMBEDDING_MODEL.")
        scores = [math.fsum(a * b for a, b in zip(vector, q)) for q in query_vectors]
        return 0.75 * scores[0] + 0.25 * scores[-1]

    indexes = sorted(range(len(docs)), key=score, reverse=True)[:TOP_MATCHES]
    return [docs[i] for i in indexes]


def respond(engine, settings, turn_id, general=False):
    with Session(engine) as db:
        turn = db.get(ChatTurn, turn_id)
        question = turn.question
        earlier = db.exec(select(ChatTurn).where(ChatTurn.lecture_id == turn.lecture_id, ChatTurn.id < turn_id,
                          ChatTurn.status.in_(["answered", "missing"])).order_by(ChatTurn.id.desc()).limit(4)).all()
        history = [{"question": t.question, "answer": " ".join(p["answer"] for p in json.loads(t.passages_json))[:900]}
                   for t in reversed(earlier)]
    points, explanation, error = [], None, None
    try:
        if general:
            explanation = general_explanation(settings, question, history)
            status = "missing"
        else:
            with Session(engine) as db:
                docs = current_passages(db, turn.lecture_id)
            if docs:
                if not settings.llm_model.strip():
                    raise AIError("Set LLM_MODEL in the project .env and restart the backend.")
                matches = top_matches(engine, settings, docs, question, history)
                sources = [{"id": i, "label": d.label, "text": d.text} for i, d in enumerate(matches, 1)]
                result = answer(settings, question, history, sources)
                for point in result.points:
                    if not 1 <= point.source <= len(matches):
                        raise AIError("The answer cited an unknown source. Please retry.")
                    points.append({"answer": point.answer, "citation": matches[point.source - 1].citation(point.quote)})
            status = "answered" if points else "missing"
    except Exception as exc:
        points = []
        status = "missing" if general else "failed"
        error = str(exc) if isinstance(exc, AIError) else "Chat could not finish. Check model access and retry."
    with Session(engine) as db:
        turn = db.get(ChatTurn, turn_id)
        turn.status, turn.error = status, error
        if general:
            turn.general = explanation
        else:
            turn.passages_json = json.dumps(points, ensure_ascii=False)
        db.commit()

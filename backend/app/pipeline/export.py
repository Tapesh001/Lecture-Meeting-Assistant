import hashlib
import json
import re
from typing import Literal

from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin
from pydantic import BaseModel
from sqlmodel import Session

from app.ai.translation import Language
from app.models import Lecture, Notebook, StudySet, Transcript
from app.pipeline.translation import translated_unit
from app.routes.notes import view

Material = Literal["notes", "summary", "transcript", "flashcards"]
Kind = Literal["heading", "caption", "body", "bullet", "literal", "formula"]
markdown = MarkdownIt("commonmark", {"html": False}).use(dollarmath_plugin)


class Block(BaseModel):
    kind: Kind
    text: str


class Document(BaseModel):
    title: str
    material: Material
    language: Language | None
    blocks: list[Block]

    def version(self):
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


def stamp(seconds):
    seconds = int(seconds)
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return (f"{hours}:" if hours else "") + f"{minutes:02}:{seconds:02}"


def build(engine, settings, lecture_id, material, language=None):
    with Session(engine) as db:
        lecture = db.get(Lecture, lecture_id)
        title, meeting = lecture.title, lecture.type == "meeting"
        transcript = db.get(Transcript, lecture_id)
        rows = json.loads(transcript.segments_json) if transcript else []
        if material == "flashcards":
            deck = db.get(StudySet, (lecture_id, "flashcards"))
            items = json.loads(deck.content)["cards"] if deck and deck.content else []
        elif material == "transcript":
            items = rows
            language = None
        else:
            book = db.get(Notebook, lecture_id)
            items = view(db, book)["sections"] if transcript else []
            if book and not transcript:
                items = json.loads(book.sections_json)
            if material == "summary":
                categories = {"discussion", "decisions"} if meeting else {"summary"}
                items = [s for s in items if s["category"] in categories]

    blocks = []
    def add(kind, value):
        if value and value.strip():
            blocks.append(Block(kind=kind, text=value))

    for i, item in enumerate(items):
        if language:
            item = translated_unit(engine, settings, language, item)
        if material == "transcript":
            add("caption", stamp(item["start_time"]) + " · " + item["speaker"])
            add("literal", item["text"])
        elif material == "flashcards":
            add("heading", f"Card {i + 1}")
            add("body", item["front"])
            add("caption", "Answer")
            add("body", item["back"])
        else:
            add("heading", item["title"])
            line = item.get("line", 0)
            if 1 <= line <= len(rows):
                add("caption", stamp(rows[line - 1]["start_time"]))
            for point in item["points"]:
                add("bullet", point)
            for action in item["actions"]:
                add("bullet", action["task"])
                add("literal", f"Owner: {action['owner']} · Deadline: {action['deadline']}")
            for slide in item.get("slides", []):
                reading = slide["reading"]
                add("caption", "Slide · " + stamp(slide["seconds"]))
                add("body", reading["title"])
                add("body", reading["text"])
                for bullet in reading["bullets"]:
                    add("bullet", bullet)
                add("body", reading["visual"])
                for formula in reading["formulas"]:
                    add("formula", formula)
            if not item["points"] and not item["actions"] and not item.get("slides"):
                add("literal", "Not mentioned in this recording.")
    return Document(title=title, material=material, language=language, blocks=blocks)


def literal_md(value):
    return re.sub(r"([\\`*_{}\[\]()<>#+!|$~.>\-])", r"\\\1", value)


def plain_prose(value):
    parts = []
    for token in markdown.parse(value):
        if token.type == "inline":
            for child in token.children or []:
                if child.type in {"text", "code_inline", "math_inline", "math_inline_double", "image"}:
                    parts.append(child.content)
                elif child.type in {"softbreak", "hardbreak"}:
                    parts.append("\n")
            parts.append("\n")
        elif token.type in {"math_block", "math_block_label", "fence", "code_block"}:
            parts.extend([token.content, "\n"])
    return "".join(parts).strip()


def text_export(doc, md=False):
    title = literal_md(doc.title) if md else doc.title
    lines = [("# " if md else "") + title, doc.material.title()]
    for block in doc.blocks:
        text = block.text
        if block.kind in {"body", "bullet"}:
            text = text if md else plain_prose(text)
        elif block.kind == "formula":
            text = "$$\n" + text + "\n$$" if md else text
        elif md:
            text = literal_md(text)
        prefix = {"heading": "## " if md else "", "bullet": "- " if md else "• "}.get(block.kind, "")
        lines.append(prefix + text)
    return "\n\n".join(lines) + "\n"

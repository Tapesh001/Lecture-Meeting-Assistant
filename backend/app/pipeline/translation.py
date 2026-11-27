import re
from collections import Counter
from copy import deepcopy

from app.ai.client import AIError
from app.ai.translation import translate
from app.pipeline.notes import cached

# Source anchors, grading keys, identifiers, slide formulas and people's names stay verbatim.
TEXT_FIELDS = {"title", "points", "task", "deadline", "question", "options", "explanation",
               "front", "back", "text", "visual", "bullets"}
MARKER = re.compile(r"⟦\d+⟧")
PROTECTED = re.compile(r"```[\s\S]*?```|`[^`\n]*`|\$\$[\s\S]*?\$\$|\$[^$\n]+\$|https?://[^\s)]+|⟦\d+⟧")
MAX_PHRASE = 2000


def fields(value, key=None):
    if isinstance(value, dict):
        for name, child in value.items():
            if name in TEXT_FIELDS and isinstance(child, str):
                yield value, name
            else:
                yield from fields(child, name)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            if key in TEXT_FIELDS and isinstance(child, str):
                yield value, index
            else:
                yield from fields(child)


def protect(text):
    # A formula can move with its sentence while its exact spelling stays local.
    literals = {}

    def marker(match):
        token = f"⟦{len(literals)}⟧"
        literals[token] = match.group()
        return token

    return PROTECTED.sub(marker, text), literals


def fragments(text):
    while len(text) > MAX_PHRASE:
        cut = text.rfind(" ", 0, MAX_PHRASE + 1)
        if cut <= 0:
            cut = MAX_PHRASE
            # An unbroken word may run directly into a protected marker.
            opening = text.rfind("⟦", 0, cut)
            token = MARKER.match(text, opening) if opening >= 0 else None
            if token and token.end() > cut:
                cut = opening
        yield from prose(text[:cut])
        text = text[cut:]
    yield from prose(text)


def prose(text):
    match = re.fullmatch(r"(\s*)(.*?)(\s*)", text, re.DOTALL)
    before, body, after = match.groups()
    yield False, before
    yield any(char.isalpha() for char in body), body
    yield False, after


def translated_unit(engine, settings, language, source):
    def build():
        value = deepcopy(source)
        pending = []
        phrases = []
        lookup = {}
        for parent, key in fields(value):
            masked, literals = protect(parent[key])
            parts = []
            for localize, fragment in fragments(masked):
                if localize:
                    if fragment not in lookup:
                        lookup[fragment] = len(phrases)
                        phrases.append(fragment)
                    parts.append(lookup[fragment])
                else:
                    parts.append(fragment)
            pending.append((parent, key, parts, literals))

        output = []
        start = 0
        while start < len(phrases):
            end, size = start, 0
            while end < len(phrases) and end - start < 48 and size + len(phrases[end]) <= 8000:
                size += len(phrases[end])
                end += 1
            output.extend(translate(settings, language, phrases[start:end]))
            start = end
        for phrase, result in zip(phrases, output, strict=True):
            if Counter(MARKER.findall(phrase)) != Counter(MARKER.findall(result)):
                raise AIError("The translation changed a protected formula or code span. Please retry.")
        for parent, key, parts, literals in pending:
            joined = "".join(output[p] if isinstance(p, int) else p for p in parts)
            parent[key] = MARKER.sub(lambda match: literals[match.group()], joined)
        if "options" in value and len({s.strip().casefold() for s in value["options"]}) != len(value["options"]):
            raise AIError("The translated quiz choices overlap. Please retry.")
        return value

    return cached(engine, ["translation-v1", settings.llm_model, language, source], build)

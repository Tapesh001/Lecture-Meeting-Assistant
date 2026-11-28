"""Score five sample recordings with saved predictions, or explicitly run the configured model."""
import argparse
import json
import re
import wave
from pathlib import Path

from app.ai.notes import compose
from app.ai.stt import transcribe_chunk
from app.config import Settings

CORPUS = Path(__file__).resolve().parents[1] / "evaluation"


def words(text):
    return re.findall(r"\w+", text.casefold())


def word_error_rate(reference, prediction):
    target, actual = words(reference), words(prediction)
    previous = list(range(len(actual) + 1))
    for i, token in enumerate(target, 1):
        current = [i]
        for j, candidate in enumerate(actual, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j-1] + (token != candidate)))
        previous = current
    return previous[-1] / len(target)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--live", action="store_true", help="Send audio to the configured Gemini models")
    options.add_argument("--predictions", type=Path, help='JSON keyed by sample ID with transcript and notes strings')
    args = parser.parse_args()
    saved = json.loads(args.predictions.read_text(encoding="utf-8")) if args.predictions else {}
    settings = Settings() if args.live else None
    if settings and not (settings.gemini_api_key.get_secret_value() and settings.stt_model and settings.llm_model):
        parser.error("Live evaluation requires GEMINI_API_KEY, STT_MODEL and LLM_MODEL.")
    for sample in json.loads((CORPUS / "samples.json").read_text(encoding="utf-8")):
        name = sample["id"]
        path = CORPUS / (name + ".wav")
        with wave.open(str(path)) as audio:
            seconds = audio.getnframes() / audio.getframerate()
            if seconds < 1:
                raise ValueError(f"{name} is too short to evaluate")
        if settings:
            segments = transcribe_chunk(settings, path, "en", [])
            evidence = [{"line": n, "text": s.text, "speaker": s.speaker} for n, s in enumerate(segments, 1)]
            sections = compose(settings, sample["kind"], evidence)
            notes = " ".join(" ".join([s.title, *s.points, *(f"{a.task} {a.owner} {a.deadline}" for a in s.actions)]) for s in sections)
            result = {"transcript": " ".join(s.text for s in segments), "notes": notes}
        elif args.predictions:
            result = saved[name]
        else:
            print(f"{name:9} {seconds:5.1f}s  {sample['kind']}  audio and reference ready")
            continue
        error = word_error_rate(sample["reference"], result["transcript"])
        tokens = " " + " ".join(words(result["notes"])) + " "
        matches = sum(" " + p + " " in tokens for p in sample["points"])
        print(f"{name:9} transcript word error {error:.0%}  notes key phrases {matches}/{len(sample['points'])}")


if __name__ == "__main__":
    run()

import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

import pypdfium2 as pdfium
from PIL import Image, ImageChops, ImageOps, ImageStat, UnidentifiedImageError
from sqlmodel import Session, select

from app.ai.client import AIError
from app.ai.vision import read_slide
from app.models import Slide, SlideSource
from app.pipeline.media import MediaError, input_options, run_tool
from app.pipeline.notes import cached

IMAGE_FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".webp": "WEBP"}
MAX_SIDE = 1600
# PDFium calls must not run concurrently within a process.
pdf_lock = Lock()


@lru_cache(maxsize=128)
def has_video(path: Path) -> bool:
    if path.suffix.lower() not in {".mp4", ".mkv", ".webm"} or not path.is_file():
        return False
    result = run_tool(["ffprobe", "-v", "error", *input_options(), "-select_streams", "V:0",
                       "-show_entries", "stream=index", "-of", "csv=p=0", str(path)], 30)
    return bool(result.stdout.strip())


def validate_deck(path):
    try:
        if path.suffix == ".pdf":
            with pdf_lock, pdfium.PdfDocument(path) as doc:
                if not len(doc):
                    raise ValueError()
        else:
            with Image.open(path, formats=[IMAGE_FORMATS[path.suffix]]) as image:
                if image.width * image.height > 50_000_000:
                    raise MediaError("Slide images can contain up to 50 megapixels.")
                image.verify()
    except (pdfium.PdfiumError, OSError, SyntaxError, ValueError, UnidentifiedImageError, Image.DecompressionBombError):
        raise MediaError("The slide file is damaged, password protected, or does not match its extension.") from None


def signature(image):
    # Horizontal gradients capture layout. A colour thumbnail distinguishes flat backgrounds.
    gray = image.convert("L").resize((33, 32), Image.Resampling.LANCZOS).tobytes()
    bits = 0
    for y in range(32):
        for x in range(32):
            at = y * 33 + x
            bits = (bits << 1) | (gray[at] > gray[at + 1])
    return bits, image.convert("RGB").resize((64, 64), Image.Resampling.LANCZOS)


def already_seen(current, seen):
    bits, thumb = current
    for old_bits, old_thumb in seen:
        if (bits ^ old_bits).bit_count() <= 8:
            delta = ImageStat.Stat(ImageChops.difference(thumb, old_thumb))
            if max(delta.rms) <= 3:
                return True
    return False


def video_frames(source, folder, interval):
    # Encode each selected frame's presentation timestamp in milliseconds into its filename.
    choose = f"select='eq(n,0)+gt(scene,0.32)+gte(t-prev_selected_t,{interval})'"
    scale = "scale=w='min(1600,iw)':h='min(1600,ih)':force_original_aspect_ratio=decrease"
    run_tool(["ffmpeg", "-v", "error", "-nostdin", *input_options(), "-i", str(source),
              "-map", "0:V:0", "-vf", f"setpts=PTS-STARTPTS,{choose},{scale}",
              "-fps_mode", "passthrough", "-enc_time_base", "1:1000", "-frame_pts", "1",
              "-q:v", "2", str(folder / "%012d.jpg")], 7200)
    seen = []
    for candidate in sorted(folder.glob("*.jpg")):
        with Image.open(candidate) as image:
            sig = signature(image)
        if not already_seen(sig, seen):
            seen.append(sig)
            yield int(candidate.stem) / 1000, candidate


def save_page(image, folder, number):
    path = folder / f"slide-{number:05d}.jpg"
    image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
    if image.mode != "RGB":
        rgba = image.convert("RGBA")
        image = Image.new("RGB", rgba.size, "white")
        image.paste(rgba, mask=rgba.getchannel("A"))
    image.save(path, "JPEG", quality=90)
    return path


def prepare(source, root, interval):
    folder = root / "slides" / source.id
    folder.mkdir(parents=True, exist_ok=True)
    path = root / source.path
    frames = []
    if source.kind == "video":
        with TemporaryDirectory(dir=folder) as temp:
            for number, (seconds, frame) in enumerate(video_frames(path, Path(temp), interval), 1):
                dest = folder / f"slide-{number:05d}.jpg"
                frame.replace(dest)
                frames.append((seconds, dest))
    elif path.suffix == ".pdf":
        with pdf_lock, pdfium.PdfDocument(path) as doc:
            for i in range(len(doc)):
                page = doc[i]
                try:
                    longest = max(page.get_size())
                    if longest <= 0 or not math.isfinite(longest):
                        raise MediaError("One PDF page has an invalid size.")
                    bitmap = page.render(scale=MAX_SIDE / longest)
                    try:
                        frames.append((None, save_page(bitmap.to_pil(), folder, i + 1)))
                    finally:
                        bitmap.close()
                finally:
                    page.close()
    else:
        with Image.open(path) as image:
            frames.append((None, save_page(ImageOps.exif_transpose(image), folder, 1)))
    if not frames:
        raise MediaError("No readable frames were found in this source.")
    return [Slide(source_id=source.id, number=i, seconds=seconds, path=dest.relative_to(root).as_posix())
            for i, (seconds, dest) in enumerate(frames, 1)]


def process_slides(engine, settings, source_id):
    with Session(engine, expire_on_commit=False) as db:
        source = db.get(SlideSource, source_id)
        try:
            frames = db.exec(select(Slide).where(Slide.source_id == source_id).order_by(Slide.number)).all()
            if not frames:
                frames = prepare(source, settings.upload_dir, settings.slide_interval_seconds)
                db.add_all(frames)
                db.commit()
            for frame in frames:
                if frame.analysis is not None:
                    continue
                path = settings.upload_dir / frame.path
                key = ["vision-v1", settings.vision_model.strip(), hashlib.sha256(path.read_bytes()).hexdigest()]
                reading = cached(engine, key, lambda: read_slide(settings, path).model_dump())
                frame.analysis = json.dumps(reading, ensure_ascii=False)
                db.commit()
            source.status = "ready"
        except Exception as exc:
            db.rollback()
            source.status = "failed"
            source.error = str(exc) if isinstance(exc, (AIError, MediaError)) else (
                "Could not process the slides. Check the source file, free disk space, and model access."
            )
        db.commit()

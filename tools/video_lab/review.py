"""One local run. Publish two isolated, byte-identical review folders."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import wave
import uuid

from media import IntakeError, fingerprint, local_path
from screen import analyse
from speech import local, prepare


def manifest(folder):
    return {p.relative_to(folder).as_posix(): fingerprint(p)
            for p in sorted(folder.rglob("*")) if p.is_file()}


def page(folder, speech, screen):
    # Keep only navigation keys in memory. Full evidence stays in JSONL.
    frames = []
    with (folder / "screen" / "frames.jsonl").open(encoding="utf8") as stream:
        for line in stream:
            r = json.loads(line)
            if r["index"] != len(frames):
                raise IntakeError("frame_order")
            frames.append([r["from_s"], r["pts"], r["status"], r["hits"],
                           r.get("boundary"), r["to_s"], r.get("peak_rgb")])
    if len(frames) != screen["frames"]:
        raise IntakeError("frame_count")
    data = dict(reviewId=uuid.uuid4().hex, frames=frames, speech=speech, base=screen["time_base"],
                missing=screen["incomplete_pairs"], counts=screen["cell_candidates"],
                threshold=screen["threshold"])
    # Data is not executable. Never splice unescaped captions into markup.
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False,
                         separators=(",", ":")).replace("<", r"\u003c")
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    return template.replace("@@DATA@@", payload)


def build(name, folder, *, budget=512*1024**2, threshold=1, before_publish=None, **options):
    started = time.monotonic()
    source = local_path(name)
    digest = fingerprint(source)
    root = Path(tempfile.mkdtemp(dir=local(folder), prefix="review-"))
    stage = root / "pending"
    stage.mkdir()
    a = stage / "A"
    a.mkdir()
    # Fixed ASCII output names. Never use any name from a subtitle or metadata.
    movie = a / ("lesson"+source.suffix.lower())
    shutil.copyfile(source, movie)
    if fingerprint(movie) != digest:
        raise IntakeError("copy_changed")
    sub = options.get("captions")
    tsv = local(sub, (".tsv", ".srt")) if sub else None
    if tsv and tsv.suffix.lower() != ".tsv":
        tsv = None
    initial = fingerprint(tsv) if tsv else None
    sound_dir, speech = prepare(movie, a, **options)
    sound_dir.rename(a / "speech")
    image_dir, screen = analyse(movie, a, budget=budget, threshold=threshold)
    image_dir.rename(a / "screen")
    if any(report["media"]["sha256"] != digest for report in (speech, screen)):
        raise IntakeError("source_changed")
    (a / "index.html").write_text(page(a, speech, screen), encoding="utf8")
    files = manifest(a)
    if files[movie.name] != digest or files["screen/frames.jsonl"] != screen["log_sha256"] or (
            files["screen/events.jsonl"] != screen["events_sha256"]):
        raise IntakeError("evidence_changed")
    shutil.copytree(a, stage / "B", copy_function=shutil.copyfile)
    if manifest(stage / "B") != files or manifest(a) != files or fingerprint(source) != digest:
        raise IntakeError("copy_changed")
    receipt = dict(source_sha256=digest, files=files, elapsed_s=round(time.monotonic()-started, 3),
                   bytes_both=2*sum(p.stat().st_size for p in a.rglob("*") if p.is_file()),
                   screen_checked=False, audio_checked=False, skill_assessed=False)
    if tsv:
        receipt["tsv"] = dict(sha256=initial, clock=options.get("clock"),
                              offset_ms=options.get("offset_ms", 0),
                              reference_sha256=(options.get("tsv_sha256") or "").lower() or None,
                              expected_count=options.get("tsv_count"))
    (stage / "receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
    if before_publish is not None:
        before_publish(stage)
    if tsv:
        from verify import check_contents
        check_contents(stage, source, tsv, initial)
    stage.rename(root / "ready")
    return root / "ready"


def main():
    p = argparse.ArgumentParser(description="Енот · Видеолаборатория")
    p.add_argument("name", help="Локальный файл MP4 или WebM")
    p.add_argument("folder", help="Существующая личная папка на локальном диске")
    p.add_argument("--captions")
    p.add_argument("--tsv-sha256", help="Полученный заранее SHA256 полного TSV")
    p.add_argument("--tsv-count", type=int, help="Ожидаемое число строк TSV")
    p.add_argument("--clock", choices=["video", "audio", "container", "pts"])
    p.add_argument("--offset-ms", type=int, default=0)
    p.add_argument("--model")
    p.add_argument("--cli")
    p.add_argument("--language", default="auto", choices=["auto", "uk", "ru", "en"])
    p.add_argument("--budget", type=int, default=512*1024**2)
    p.add_argument("--threshold", type=int, default=1)
    p.add_argument("--open", action="store_true", help="Открыть экран A в Windows")
    args = vars(p.parse_args())
    launch = args.pop("open")
    print("Подготовка двух копий с оригиналом. При сбое повторите запуск в новой папке.")
    try:
        ready = build(**args)
    except (ValueError, ArithmeticError, OSError, KeyError, wave.Error, EOFError) as exc:
        print("Подготовка прервана. Папки pending не использовать.",
              str(exc) if isinstance(exc, IntakeError) else "Проверьте файл, место и программы.")
        raise SystemExit(2)
    print("Откройте index.html отдельно в A и B внутри", ready)
    if launch and os.name == "nt":
        try:
            os.startfile(str(ready / "A" / "index.html"))
        except OSError:
            print("Откройте файл вручную.")


if __name__ == "__main__":
    main()

"""One local run. Publish two isolated, byte-identical review folders."""
import argparse
from bisect import bisect_right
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
from speech import local, prepare, srt_reference


def manifest(folder):
    return {p.relative_to(folder).as_posix(): fingerprint(p)
            for p in sorted(folder.rglob("*")) if p.is_file()}


def timing_events(frames, track):
    """Mirror review.html pauseAt. A known gap belongs to intervals, not its left frame."""
    limits = [track.get(key) for key in ("hold_threshold_s", "stretch_threshold_s")]
    limit = min((v for v in limits if v is not None), default=float("inf"))
    spacing = float("inf")
    if len(frames) > 1 and any(r[4] == "unknown" for r in frames):
        steps = sorted(frames[i][0]-frames[i-1][0] for i in range(1, len(frames)))
        spacing = 1.5*steps[(len(steps)-1)//2]
        del steps

    def length(i):
        row = frames[i]
        if row[5] is not None:
            return row[5]-row[0]
        if i+1 < len(frames) and frames[i+1][4] == "unknown":
            return frames[i+1][0]-row[0]
        return 0

    def step(i):
        return frames[i+1][0]-frames[i][0] if i+1 < len(frames) else 0

    def slow(i, measure):
        value = measure(i)
        if value <= 0:
            return False
        nearby = sorted(v for j in range(max(0, i-5), min(len(frames), i+6))
                        if j != i and (v := measure(j)) > 0)
        return len(nearby) >= 4 and value > 1.5*nearby[len(nearby)//2]+1e-9

    for i, row in enumerate(frames):
        start, end = row[0], row[5]
        following = frames[i+1] if i+1 < len(frames) else None
        if end is not None and end-start > limit+1e-9:
            yield start, end, "hold"
        elif following and following[4] == "unknown" and step(i) > spacing+1e-9:
            yield start, following[0], "spacing"
        elif slow(i, length):
            yield (start, end, "frame") if end is not None else (start, following[0], "spacing")
        elif following and following[4] != "gap" and slow(i, step):
            yield start, following[0], "step" if end is not None else "spacing"


def mark_stretches(frames, speech):
    """First half-open intersection per type. TSV gives points only."""
    captions = speech.get("captions")
    if not captions or not captions["rows"]:
        return
    track = next(t for t in speech["media"]["streams"] if t["kind"] == "video")

    def attach(events, flag):
        # Retain only increasing right edges. A contained interval cannot
        # be the first match. Bisect on ends also handles nested cues.
        ends, index = [], []
        for left, right, kind in events:
            if not ends or right > ends[-1]:
                ends.append(right)
                index.append((left, right, kind))
        for cue in captions["rows"]:
            start, end = cue["start_pts_s"], cue["end_pts_s"]
            i = bisect_right(ends, start)
            if i == len(index):
                continue
            left, right, kind = index[i]
            if (left > start if end is None else left >= end):
                continue
            if flag not in cue["flags"]:
                cue["flags"].append(flag)
            if "video_hint" not in cue or left < cue["video_hint"][0]:
                cue["video_hint"] = [left, right, kind]

    events = list(timing_events(frames, track))
    attach((e for e in events if e[2] == "hold"), "possible_video_hold")
    attach((e for e in events if e[2] != "hold"), "video_timing_change")
    attach(sorted((g["from_s"], g["to_s"], g["kind"]) for g in track.get("intervals", [])),
           "video_discontinuity")


def page(folder, speech, screen):
    # Keep only navigation keys in memory. Full evidence stays in JSONL.
    frames = []
    with (folder / "screen" / "frames.jsonl").open(encoding="utf8") as stream:
        for line in stream:
            r = json.loads(line)
            if r["index"] != len(frames):
                raise IntakeError("frame_order")
            # Four hex digits per hit in ascending mask order: step, reference.
            hits = r["hits"]
            if hits != sorted(set(hits)):
                raise IntakeError("frame_order")
            cells = {k: (step, ref) for k, step, _, ref in r["cells"]}
            peaks = "".join("%02x%02x" % cells[k] for k in hits)
            frames.append([r["from_s"], r["pts"], r["status"], r["hits"],
                           r.get("boundary"), r["to_s"], r.get("peak_rgb"), peaks, r.get("near_anchor_peak")])
            # Count all changed pixels, including tiles below the event threshold.
            if r.get("peak_rgb"):
                # A reference-only difference is not movement since the preceding frame.
                mask = sum(1 << k for k, step, area, _ in r["cells"] if step and area)
                frames[-1].extend((sum(cell[2] for cell in r["cells"]), mask))
    if len(frames) != screen["frames"]:
        raise IntakeError("frame_count")
    mark_stretches(frames, speech)
    data = dict(reviewId=uuid.uuid4().hex, frames=frames, speech=speech, base=screen["time_base"],
                missing=screen["incomplete_pairs"], counts=screen["cell_candidates"],
                grid=screen.get("grid"), threshold=screen["threshold"])
    # Data is not executable. Never splice unescaped captions into markup.
    payload = json.dumps(data, ensure_ascii=True, allow_nan=False,
                         separators=(",", ":")).replace("<", r"\u003c")
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    return template.replace("@@DATA@@", payload)


def build(name, folder, *, budget=512*1024**2, threshold=1, before_publish=None, checkpoint=None, selected=None, **options):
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
    incoming = local(sub, (".tsv", ".srt")) if sub else None
    tsv = incoming if incoming and incoming.suffix.lower() == ".tsv" else None
    initial = fingerprint(incoming) if incoming else None
    sound_dir, speech = prepare(movie, a, **options)
    sound_dir.rename(a / "speech")
    image_dir, screen = analyse(movie, a, budget=budget, threshold=threshold)
    image_dir.rename(a / "screen")
    if any(report["media"]["sha256"] != digest for report in (speech, screen)):
        raise IntakeError("source_changed")
    (a / "index.html").write_text(page(a, speech, screen), encoding="utf8")
    # Only the private staging copy, before sealing either side.
    (a / "speech/result.json").write_text(json.dumps(speech, ensure_ascii=False, indent=2), encoding="utf8")
    files = manifest(a)
    if files[movie.name] != digest or files["screen/frames.jsonl"] != screen["log_sha256"] or (
            files["screen/events.jsonl"] != screen["events_sha256"]):
        raise IntakeError("evidence_changed")
    receipt = dict(source_sha256=digest, files=files, elapsed_s=round(time.monotonic()-started, 3),
                   bytes_both=2*sum(p.stat().st_size for p in a.rglob("*") if p.is_file()),
                   screen_checked=False, audio_checked=False, skill_assessed=False)
    if incoming and not tsv:
        ref = srt_reference(initial, len(speech["captions"]["rows"]),
                            options.get("srt_sha256"), options.get("srt_count"))
        receipt["srt"] = dict(sha256=initial, clock=options.get("clock"),
                              offset_ms=options.get("offset_ms", 0), reference=ref)
    if tsv:
        receipt["tsv"] = dict(sha256=initial, clock=options.get("clock"),
                              offset_ms=options.get("offset_ms", 0),
                              reference_sha256=(options.get("tsv_sha256") or "").lower() or None,
                              expected_count=options.get("tsv_count"))
    # Bind the selected inputs before creating a reusable checkpoint.
    if selected:
        for key, value in selected.items():
            if key == "media":
                if digest != value:
                    raise IntakeError("source_changed")
            elif key in ("model_sha256", "engine_sha256") and speech["asr"] == "mix_loss":
                continue
            elif speech.get(key) != value:
                raise IntakeError("selection_changed")
    caption = local(sub, (".tsv", ".srt")) if sub else None
    if caption and fingerprint(caption) != speech["caption_sha256"]:
        raise IntakeError("caption_changed")
    receipt["recovery_version"] = 1
    receipt["external_text"] = (dict(suffix=caption.suffix.lower(), sha256=speech["caption_sha256"])
                                if caption else None)
    from verify import ordinary
    ordinary(a)
    if manifest(a) != files or fingerprint(source) != digest:
        raise IntakeError("copy_changed")
    raw = json.dumps(receipt, indent=2).encode("utf8")
    point = root / "recover.json"
    with point.open("xb") as out:
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
    import hashlib
    pin = hashlib.sha256(raw).hexdigest()
    if fingerprint(point) != pin:
        raise IntakeError("checkpoint_changed")
    print("Точка восстановления", point, "\nСохраните отдельно SHA256", pin, flush=True)
    if checkpoint is not None:
        checkpoint(point, pin)
    reserve(stage, receipt["bytes_both"] // 2)
    shutil.copytree(a, stage / "B", copy_function=shutil.copyfile)
    publish(root, stage, source, caption, raw, before_publish)
    return root / "ready"


def reserve(folder, size):
    if shutil.disk_usage(folder).free < size + 1024**2:
        raise IntakeError("Недостаточно места для копий. Сохраните точку восстановления.")


def validate(stage, source, caption, raw):
    from verify import check_contents, ordinary
    ordinary(stage)
    info = json.loads(raw)
    external = info["external_text"]
    if bool(external) != bool(caption) or (external and (
            caption.suffix.lower() != external["suffix"] or fingerprint(caption) != external["sha256"])):
        raise IntakeError("caption_changed")
    tsv = caption if caption and caption.suffix.lower() == ".tsv" else None
    if (stage / "receipt.json").read_bytes() != raw:
        raise IntakeError("receipt_changed")
    check_contents(stage, source, tsv, external["sha256"] if tsv else None)
    if (stage / "receipt.json").read_bytes() != raw or fingerprint(source) != info["source_sha256"]:
        raise IntakeError("inputs_changed")


def publish(root, stage, source, caption, raw, callback=None):
    with (stage / "receipt.json").open("xb") as out:
        out.write(raw)
    if callback is not None:
        callback(stage)
    validate(stage, source, caption, raw)
    if os.path.lexists(root / "ready"):
        raise IntakeError("ready_exists")
    stage.rename(root / "ready")


def resume(point, pin, original, captions=None):
    """Rebuild from complete A only. No commands, paths or model from the checkpoint."""
    import hashlib
    from verify import ordinary, check_evidence
    point = Path(point)
    if point.name != "recover.json" or point.is_symlink() or point.parent.is_symlink():
        raise IntakeError("invalid_checkpoint")
    point = local(point, (".json",))
    root = point.parent
    ordinary(point)
    raw = point.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin.strip().lower():
        raise IntakeError("untrusted_checkpoint")
    info = json.loads(raw)
    if info.get("recovery_version") != 1:
        raise IntakeError("checkpoint_version")
    source = local_path(original)
    if fingerprint(source) != info["source_sha256"]:
        raise IntakeError("wrong_source")
    caption = local(captions, (".tsv", ".srt")) if captions else None
    external = info["external_text"]
    if bool(external) != bool(caption) or (external and (
            caption.suffix.lower() != external["suffix"] or fingerprint(caption) != external["sha256"])):
        raise IntakeError("caption_changed")
    ready = root / "ready"
    if os.path.lexists(ready):
        validate(ready, source, caption, raw)
        return ready
    pending = root / "pending"
    ordinary(pending)
    a = pending / "A"
    if manifest(a) != info["files"]:
        raise IntakeError("checkpoint_A_changed")
    check_evidence(a, info["files"])
    reserve(root, info["bytes_both"])
    stage = Path(tempfile.mkdtemp(dir=root, prefix="retry-"))
    for side in "AB":
        shutil.copytree(a, stage / side, copy_function=shutil.copyfile, symlinks=True)
    publish(root, stage, source, caption, raw)
    return ready


def main():
    p = argparse.ArgumentParser(description="Енот · Видеолаборатория")
    p.add_argument("name", help="Локальный файл MP4 или WebM")
    p.add_argument("folder", help="Существующая личная папка на локальном диске")
    p.add_argument("--srt-sha256", help="Заранее сохранённый SHA256 полного SRT")
    p.add_argument("--srt-count", type=int, help="Ожидаемое число реплик SRT")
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
    print("Подготовка двух копий с оригиналом. При обрыве после контрольной точки используйте recover.py.")
    try:
        ready = build(**args)
    except (ValueError, ArithmeticError, OSError, KeyError, wave.Error, EOFError) as exc:
        print("Подготовка прервана. Папки pending не использовать.",
              str(exc) if isinstance(exc, IntakeError) else "Проверьте файл, место и программы.")
        raise SystemExit(2)
    print("Откройте index.html отдельно в A и B внутри", ready)
    if args["captions"] and Path(args["captions"]).suffix.lower() == ".srt":
        print("SRT совпал с заданным SHA256." if args["srt_sha256"] else
              "Без внешней суммы SRT. Число реплик не доказывает сохранность текста.")
        print("Полнота речи не проверена.")
    if launch and os.name == "nt":
        try:
            os.startfile(str(ready / "A" / "index.html"))
        except OSError:
            print("Откройте файл вручную.")


if __name__ == "__main__":
    main()

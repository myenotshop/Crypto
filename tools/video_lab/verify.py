"""Check both local copies against a trusted original and build receipt."""
import argparse
import hashlib
import json
import stat
from os.path import samestat
from fractions import Fraction
from itertools import zip_longest
from timeline import inspect_tsv
from pathlib import Path

from media import IntakeError, fingerprint, local_path
from review import manifest
from speech import local, parse, srt_reference


PAIR_NOTE = ("Видео выбрано вне папки пары. Происхождение выбранных файлов не доказано. "
             "Отдельная копия с теми же байтами пройдёт сверку.")


def ordinary(path, external=()):
    meta = path.lstat()
    if (not (stat.S_ISREG(meta.st_mode) or stat.S_ISDIR(meta.st_mode))
            or getattr(meta, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise IntakeError("link_or_special_file")
    if stat.S_ISDIR(meta.st_mode):
        for child in path.iterdir():
            ordinary(child, external)
    else:
        for identity, message in external:
            if samestat(meta, identity):
                raise IntakeError(message)
        if meta.st_nlink != 1:
            raise IntakeError("shared_file")


def check_tsv(folder, binding, original, expected_sha, expected_count=None):
    """Check saved rows and page separately, including legacy 0.2 packages."""
    where = folder.name + "/speech/source.tsv"
    try:
        raw = (folder/"speech/source.tsv").read_bytes()
        if original is not None:
            external = local(original, (".tsv",)).read_bytes()
            if raw != external:
                for i, (a, b) in enumerate(zip_longest(raw.splitlines(True),
                                                       external.splitlines(True)), 1):
                    if a != b:
                        raise IntakeError(f"{where} · строка {i} · байты")
        if expected_count is not None and (type(expected_count) is not int or expected_count < 1):
            raise IntakeError(where + " · задайте положительное целое число строк TSV")
        try:
            info = inspect_tsv(raw, digest=expected_sha, expected=expected_count)
        except ValueError as exc:
            raise IntakeError(f"{where} · TSV · {exc}") from None
        sha = info["sha256"]
        where = folder.name + "/speech/result.json"
        report = json.loads((folder/"speech/result.json").read_bytes())
        tracks = {r["kind"]: r["first_pts_s"] for r in report["media"]["streams"]}
        clock = report["caption_clock"]
        origin = {"video": tracks["video"], "audio": tracks.get("audio"),
                  "container": report["media"]["start_s"], "pts": 0}[clock]
        offset = report["captions"]["offset_ms"]
        if type(offset) is not int or origin is None:
            raise IntakeError(where + " · отсчёт")
        meta = report.get("tsv")
        if binding is not None or meta is not None:
            if (not binding or not meta or binding["sha256"] != sha or
                    binding["clock"] != clock or binding["offset_ms"] != offset or
                    binding["reference_sha256"] not in (None, sha) or
                    binding["expected_count"] not in (None, info["row_count"]) or
                    meta != dict(reference_sha256=binding["reference_sha256"],
                                 expected_count=binding["expected_count"],
                                 count=info["row_count"], last_stamp=info["last_start"])):
                raise IntakeError(where + " · версия TSV или отсчёт")
        for name in ("speech/result.json", "index.html"):
            where = folder.name + "/" + name
            data = report
            if name == "index.html":
                html = (folder/name).read_text(encoding="utf8")
                marker = '<script id="data" type="application/json">'
                if html.count(marker) != 1:
                    raise IntakeError(where + " · блок данных")
                data = json.loads(html.split(marker, 1)[1].split("</script>", 1)[0])["speech"]
            caps = data["captions"]
            if (data["caption_sha256"] != sha or caps["sha256"] != sha or
                    data.get("tsv") != meta or data["caption_clock"] != clock or
                    caps["offset_ms"] != offset or caps["origin_pts_s"] != origin):
                raise IntakeError(where + " · версия TSV или отсчёт")
            seen = set()
            for i, (src, row) in enumerate(zip_longest(info["rows"], caps["rows"]), 1):
                if src is None or not isinstance(row, dict):
                    raise IntakeError(f"{where} · строка {i} · длина ряда")
                ms = src["start_s"] * 1000
                pts = float(Fraction(str(origin)) + Fraction(ms + offset, 1000))
                fields = dict(number=i, stamp=src["stamp"], text=src["text"], start_ms=ms,
                              end_ms=None, start_pts_s=pts, end_pts_s=None, video_s=pts-tracks["video"])
                for field, value in fields.items():
                    if field not in row or type(row[field]) is not type(value) or row[field] != value:
                        raise IntakeError(f"{where} · строка {i} · {field}")
                if ("same_start" in row["flags"]) != (pts in seen):
                    raise IntakeError(f"{where} · строка {i} · same_start")
                seen.add(pts)
    except IntakeError:
        raise
    except (KeyError, TypeError, AttributeError, ArithmeticError, OSError, RecursionError, ValueError):
        raise IntakeError(where + " · проверьте файл, формат и контрольную сумму") from None


def check_srt(folder, receipt, srt_sha256=None, srt_count=None):
    """Re-read original bytes. Legacy receipts cannot attest the chosen clock."""
    where = folder.name + "/speech/source.srt"
    try:
        raw = (folder/"speech/source.srt").read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        if "external_text" in receipt and receipt["external_text"] != dict(suffix=".srt", sha256=sha):
            raise IntakeError(where + " · версия SRT")
        rows = parse(raw, ".srt")
        srt_reference(sha, len(rows), srt_sha256, srt_count)
        saved = receipt.get("srt", {}).get("reference")
        if saved is not None:
            ref = srt_reference(sha, len(rows), saved["reference_sha256"], saved["expected_count"])
            if ref != saved:
                raise IntakeError(where + " · эталон SRT")
        where = folder.name + "/speech/result.json"
        report = json.loads((folder/"speech/result.json").read_bytes())
        tracks = report["media"]["streams"]
        first = next(t["first_pts_s"] for t in tracks if t["kind"] == "video")
        audio = [t["first_pts_s"] for t in tracks if t["kind"] == "audio"]
        clock = report["caption_clock"]
        offset = report["captions"]["offset_ms"]
        origin = {"video": first, "audio": audio[0] if len(audio) == 1 else None,
                  "container": report["media"]["start_s"], "pts": 0}[clock]
        if origin is None or type(offset) is not int:
            raise IntakeError(where + " · отсчёт SRT")
        if "srt" in receipt:
            binding = receipt["srt"]
            if (binding["sha256"] != sha or binding["clock"] != clock or
                    type(binding["offset_ms"]) is not int or binding["offset_ms"] != offset):
                raise IntakeError(where + " · привязка SRT")
        base = Fraction(str(origin))
        for name in ("speech/result.json", "index.html"):
            where = folder.name + "/" + name
            data = report
            if name == "index.html":
                html = (folder/name).read_text(encoding="utf8")
                marker = '<script id="data" type="application/json">'
                _, found, tail = html.partition(marker)
                payload, closed, _ = tail.partition("</script>")
                if not found or not closed or marker in tail:
                    raise IntakeError(where + " · блок данных")
                data = json.loads(payload)["speech"]
            if json.dumps(data.get("srt_reference"), sort_keys=True) != json.dumps(saved, sort_keys=True):
                raise IntakeError(where + " · эталон SRT")
            caps = data["captions"]
            if (data["caption_sha256"] != sha or caps["sha256"] != sha or
                    data["caption_clock"] != clock or type(caps["offset_ms"]) is not int or
                    caps["offset_ms"] != offset or type(caps["origin_pts_s"]) not in (int, float)
                    or caps["origin_pts_s"] != origin or not isinstance(caps["rows"], list)):
                raise IntakeError(where + " · версия SRT или отсчёт")
            for i, (src, row) in enumerate(zip_longest(rows, caps["rows"]), 1):
                if src is None or not isinstance(row, dict):
                    raise IntakeError(f"{where} · SRT · реплика {i}")
                start = float(base + Fraction(src["start_ms"] + offset, 1000))
                end = float(base + Fraction(src["end_ms"] + offset, 1000))
                for key, value in dict(src, start_pts_s=start, end_pts_s=end, video_s=start-first).items():
                    if type(row.get(key)) is not type(value) or row[key] != value:
                        raise IntakeError(f"{where} · SRT · реплика {i} · {key}")
    except IntakeError:
        raise
    except (KeyError, TypeError, AttributeError, StopIteration, ArithmeticError,
            OSError, RecursionError, ValueError):
        raise IntakeError(where + " · проверьте SRT, отчёт и страницу") from None


def tsv_status(digest, count, original=None):
    checks = []
    if original:
        checks.append("Сверено с TSV вне папки пары.")
    if digest is not None:
        checks.append("Байты TSV совпали с заданным SHA256.")
    if count is not None:
        checks.append(f"Совпало число строк TSV ({count}).")
        if not original and digest is None:
            checks.append("Текст не проверен.")
    if not checks:
        checks.append("Полнота TSV не подтверждена.")
    return " ".join(checks) + " Полнота речи и соответствие звуку не проверены."


def verify(folder, original, tsv=None, tsv_sha256=None, *, tsv_count=None, srt_sha256=None, srt_count=None,
           trusted=None):
    count, _ = verify_pair(folder, original, tsv, tsv_sha256, tsv_count=tsv_count,
                           srt_sha256=srt_sha256, srt_count=srt_count, trusted=trusted)
    return count


def verify_pair(folder, original, tsv=None, tsv_sha256=None, *, tsv_count=None, srt_sha256=None,
                srt_count=None, trusted=None):
    """Return count and digest of the receipt actually checked. None opts out of pinning."""
    root = local(folder)
    if root.name != "ready":
        raise IntakeError("not_ready")
    movie = local_path(original)
    if tsv is not None:
        tsv = local(tsv, (".tsv",))
    # Pair verification only. Compare file IDs in the existing safety walk,
    # including aliases where resolved path components differ across drives.
    external = []
    for path, kind in ((movie, "видео"), (tsv, "TSV")):
        if path is None:
            continue
        message = f"Выберите {kind} вне папки пары, без ссылок на её файлы."
        if root in path.parents:
            raise IntakeError(message)
        external.append((path.stat(), message))
    receipt = root / "receipt.json"
    ordinary(receipt)
    stamp = fingerprint(receipt)
    if trusted is not None and (not isinstance(trusted, str) or trusted.strip().lower() != stamp):
        raise IntakeError("SHA256 квитанции не совпал с сохранённым эталоном.")
    count = check_set(root, movie, ("A", "B"), tsv, tsv_sha256, source_ids=external,
                      tsv_count=tsv_count, srt_sha256=srt_sha256, srt_count=srt_count,
                      receipt_stamp=stamp)
    if fingerprint(receipt) != stamp:
        raise IntakeError("Квитанция изменилась.")
    return count, stamp


def receipt_status(stamp, pinned):
    status = ("Квитанция совпала с заданным эталоном." if pinned else
              "Квитанция не сверена с эталоном. Другая подготовка может пройти проверку.")
    return f"{status} Автор и полнота урока не проверены.\nSHA256 receipt.json — {stamp}"


def check_contents(root, original, tsv=None, tsv_sha256=None, *, tsv_count=None, srt_sha256=None, srt_count=None):
    """Also used by the builder before publication of its own stage."""
    return check_set(root, local_path(original), ("A","B"), tsv, tsv_sha256,
                     tsv_count=tsv_count, srt_sha256=srt_sha256, srt_count=srt_count)


def verify_single(folder, trusted, *, tsv_sha256=None, tsv_count=None, srt_sha256=None, srt_count=None):
    root = local(folder)
    receipt = root/"receipt.json"
    if root.name != "single":
        raise IntakeError("not_single")
    ordinary(root)
    if fingerprint(receipt) != trusted:
        raise IntakeError("untrusted_receipt")
    labels = {p.name for p in root.iterdir()} & {"A","B"}
    if len(labels) != 1:
        raise IntakeError("one_copy_required")
    side = labels.pop()
    movies = [root/side/name for name in ("lesson.mp4","lesson.webm") if (root/side/name).is_file()]
    if len(movies) != 1:
        raise IntakeError("missing_movie")
    count = check_set(root, movies[0], (side,), tsv_sha256=tsv_sha256, tsv_count=tsv_count,
                      srt_sha256=srt_sha256, srt_count=srt_count, receipt_stamp=trusted)
    if fingerprint(receipt) != trusted:
        raise IntakeError("changed_receipt")
    return side,count


def check_evidence(folder, expected):
    dirs = {parent.as_posix() for name in expected for parent in Path(name).parents
            if parent != Path(".")}
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_dir()}
    if actual != dirs:
        raise IntakeError("unexpected_contents")
    screen = json.loads((folder/"screen/screen.json").read_bytes())
    if (screen.get("log_sha256") != expected.get("screen/frames.jsonl") or
            screen.get("events_sha256") != expected.get("screen/events.jsonl")):
        raise IntakeError("evidence_changed")


def check_set(root, source, labels, tsv=None, tsv_sha256=None, *, tsv_count=None, srt_sha256=None, srt_count=None,
              source_ids=(), receipt_stamp=None):
    ordinary(root, source_ids)
    if {p.name for p in root.iterdir()} != {"receipt.json",*labels}:
        raise IntakeError("unexpected_contents")
    digest = fingerprint(source)
    raw = (root / "receipt.json").read_bytes()
    if receipt_stamp is not None and hashlib.sha256(raw).hexdigest() != receipt_stamp:
        raise IntakeError("changed_receipt")
    receipt = json.loads(raw)
    if not isinstance(receipt, dict) or receipt.get("source_sha256") != digest:
        raise IntakeError("wrong_source")
    expected = receipt.get("files")
    movie = "lesson" + source.suffix.lower()
    if (not isinstance(expected, dict) or expected.get(movie) != digest or
            not {"index.html", "speech/result.json", "screen/frames.jsonl",
                 "screen/events.jsonl", "screen/screen.json"} <= expected.keys()):
        raise IntakeError("receipt_incomplete")
    if (tsv is not None or tsv_sha256 is not None or tsv_count is not None) and "speech/source.tsv" not in expected:
        raise IntakeError("В пакете нет TSV.")
    if (srt_sha256 is not None or srt_count is not None) and "speech/source.srt" not in expected:
        raise IntakeError("В пакете нет внешнего SRT.")
    for label in labels:
        folder = root/label
        if ("speech/source.tsv" in expected or tsv is not None or tsv_sha256 is not None
                or "tsv" in receipt or (folder/"speech/source.tsv").exists()):
            check_tsv(folder, receipt.get("tsv"), tsv, tsv_sha256, tsv_count)
        if manifest(folder) != expected:
            raise IntakeError("changed_" + label)
        external = receipt.get("external_text")
        if ("speech/source.srt" in expected or "srt" in receipt or
                (isinstance(external, dict) and external.get("suffix") == ".srt")):
            check_srt(folder, receipt, srt_sha256, srt_count)
        check_evidence(folder, expected)
    return len(expected)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Сверить две копии с квитанцией и исходным видео")
    p.add_argument("ready")
    p.add_argument("original")
    p.add_argument("--receipt-sha256", help="SHA256 квитанции, сохранённый отдельно при подготовке")
    p.add_argument("--tsv", help="Оригинал TSV вне копий")
    p.add_argument("--tsv-sha256", help="Отдельно сохранённый SHA256 TSV")
    p.add_argument("--tsv-count", type=int, help="Ожидаемое число строк TSV")
    p.add_argument("--srt-sha256", help="Заранее сохранённый SHA256 полного SRT")
    p.add_argument("--srt-count", type=int, help="Ожидаемое число реплик SRT")
    args = p.parse_args()
    try:
        count, stamp = verify_pair(args.ready, args.original, args.tsv, args.tsv_sha256,
                                   tsv_count=args.tsv_count, srt_sha256=args.srt_sha256,
                                   srt_count=args.srt_count, trusted=args.receipt_sha256)
    except (OSError, ValueError, RecursionError) as exc:
        print("Сверка не пройдена.", str(exc) if isinstance(exc, IntakeError) else "Проверьте путь и квитанцию.")
        raise SystemExit(2)
    print(receipt_status(stamp, args.receipt_sha256 is not None))
    print(PAIR_NOTE)
    if args.srt_sha256 is not None:
        print("Байты SRT совпали с заданным SHA256. Полнота речи не проверена.")
    elif args.srt_count is not None:
        print("Совпало число реплик SRT. Содержание с внешней версией не сверено.")
    if args.tsv or args.tsv_sha256 is not None or args.tsv_count is not None:
        print(tsv_status(args.tsv_sha256, args.tsv_count, args.tsv))
    elif args.srt_sha256 is None and args.srt_count is None:
        print("Внешняя версия текста при этой проверке не задана.")
    print(f"Совпало файлов в каждой копии — {count}.")

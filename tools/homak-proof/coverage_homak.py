"""Структурная сверка SRT и сквозных таблиц Хомяка. Python 3.10+, только чтение.

python -B coverage_homak.py --root /path/to/Crypto
0 = структура корректна (могут оставаться открытые диапазоны).
1 = нарушение структуры или пропуск при --require-complete.
Смысл, качество распознавания, видео, звук, навыки и торговля не оцениваются.
"""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote
from collections import Counter

NOTES = Path("внешние-материалы/енот-исследования/обучение-енота")
SUBS = Path("курс-транскрипции")
# R37, main 1ff5bcc125fcabb6dbb0c004ff1e6551717a84d1.
# Фиксированное число не даёт потерять последний сегмент или целый файл.
CATALOG = {
    "1": ("1. Лекція Структура ринку.srt", 2324),
    "2": ("2. Лекція «Ліквідність».srt", 2836),
    "3.1": ("3.1 Лекція Інструменти для торгівлі.srt", 897),
    "3.2": ("3.2 Лекція Інструменти для торгівлі.srt", 668),
    "4": ("4. Лекція ПАТТЕРНИ - БОКОВИК.srt", 1278),
    "5": ("5. РОЗБІР КОНТЕКСТУ.srt", 1701),
    "6.1": ("6.1 ІНДИКАТОРИ.srt", 1417),
    "6.2": ("6.2 ІНДИКАТОРИ.srt", 158),
    "7": ("7. MARKET MAKER MODEL.srt", 1125),
    "8": ("8. РИЗИК-МЕНЕДЖМЕНТ.srt", 1667),
    "9": ("9. ПСИХОЛОГІЯ.srt", 1673),
    "10.1": ("10.1 Лекція BACKTESTING, РИНОК FOREX, PROP TRADING.srt", 961),
    "10.2": ("10.2 Лекція BACKTESTING, РИНОК FOREX, PROP TRADING.srt", 931),
}
BASE_NOTES = {"1", "3.1", "3.2", "6.2"}
STAMP = r"\d{2}:[0-5]\d:[0-5]\d,\d{3}"
TIMING = re.compile(rf"({STAMP})\s*-->\s*({STAMP})")
TARGET = re.compile(r"\[(\d+)(?:\s*[-–—]\s*(\d+))?\]\(([^#]+)#L(\d+)-L(\d+)\)")
HEADER = re.compile(r"^\|\s*(?:SRT|Сегменты|Реплики)\s*\|\s*Время[^|]*\|", re.I)


def millis(stamp):
    h, m, s, ms = map(int, re.split("[:,]", stamp))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def ranges(numbers):
    """Сжать отсортированные номера в замкнутые диапазоны [первый, последний]."""
    result = []
    for n in numbers:
        if result and result[-1][1] + 1 == n:
            result[-1][1] = n
        else:
            result.append([n, n])
    return result


def read_lines(path, errors):
    try:
        return path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as exc:
        errors.append({"kind": "input", "file": path.name, "reason": type(exc).__name__})
        return []


def subtitles(lines, expected, errors):
    """Проверить номера и времена. Использовать реальные границы строк многострочных реплик."""
    index = {}
    pauses = []
    previous = 0
    total_gap = 0
    long_pauses = []
    i = 0
    last_id = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        start = i
        while i < len(lines) and lines[i].strip():
            i += 1
        block = lines[start:i]
        timing = TIMING.fullmatch(block[1].strip()) if len(block) >= 3 else None
        if not timing or not re.fullmatch(r"[0-9]{1,8}", block[0].strip()):
            errors.append({"kind": "invalid_srt_block", "line": start + 1})
            continue
        cue = int(block[0])
        a, b = map(millis, timing.groups())
        if not 1 <= cue <= expected or cue <= last_id or a < previous or b <= a:
            errors.append({"kind": "invalid_order_or_time", "line": start + 1, "cue": cue})
            continue
        if a > previous:
            pauses.append(a - previous)
            total_gap += a - previous
            if a - previous >= 12_000:
                long_pauses.append({"before_cue": cue, "start_ms": previous, "end_ms": a})
        index[cue] = (start + 1, i)
        previous = b
        last_id = cue
    missing = ranges(n for n in range(1, expected + 1) if n not in index)
    if missing:
        errors.append({"kind": "missing_srt_cues", "ranges": missing})
    return index, {"count": len(pauses), "duration_ms": total_gap, "ge_12s": long_pauses,
                   "last_caption_end_ms": previous}


def rows(lines):
    """Только строки таблицы с колонками реплик, времени и комментария, вне блоков кода."""
    table = False
    fence = ""
    for line_no, line in enumerate(lines, 1):
        line = line.strip()
        if line.startswith(("~~~", chr(96) * 3)):
            fence = "" if fence == line[:3] else fence or line[:3]
            table = False
            continue
        if fence or not line.startswith("|"):
            table = False
            continue
        if HEADER.match(line):
            title = line.split("|")[3].strip().casefold()
            table = title not in {"оглавление", "содержание", "тема", "ссылка", "заголовок", "название"}
            continue
        if table and not re.match(r"^\|\s*:?-{2,}", line):
            yield line_no, [v.strip() for v in line.strip("|").split("|")]


def check_notes(path, srt_path, index, expected, errors):
    mentions = Counter()
    links = Counter()
    valid_rows = 0
    all_rows = 0
    for line_no, cells in rows(read_lines(path, errors)):
        all_rows += 1
        detail = {"file": path.name, "line": line_no}
        match = TARGET.fullmatch(cells[0])
        if not match or len(cells) < 3 or not cells[1] or not re.search(r"[^\W\d_]", cells[2]):
            errors.append({"kind": "invalid_row", **detail})
            continue
        first, last, target, left, right = match.groups()
        a, b = int(first), int(last or first)
        ref = Path(unquote(target))
        try:
            same_file = not ref.is_absolute() and (
                (path.parent / ref).resolve(strict=True) == srt_path.resolve(strict=True)
            )
        except (OSError, ValueError, RuntimeError):
            same_file = False
        if not same_file:
            errors.append({"kind": "wrong_srt_file", **detail})
            continue
        links[int(left), int(right)] += 1
        if not 1 <= a <= b <= expected or any(n not in index for n in range(a, b + 1)):
            errors.append({"kind": "wrong_cue_range", "range": [a, b], **detail})
            continue
        actual = [index[a][0], index[b][1]]
        if actual != [int(left), int(right)]:
            errors.append({"kind": "wrong_source_lines", "expected": actual,
                           "linked": [int(left), int(right)], **detail})
            continue
        mentions.update(range(a, b + 1))
        valid_rows += 1
    if not all_rows:
        errors.append({"kind": "no_commentary_rows", "file": path.name})
    repeated = ranges(sorted(k for k, v in mentions.items() if v > 1))
    if repeated:
        errors.append({"kind": "duplicate_cues", "ranges": repeated})
    return mentions, valid_rows, sum(v - 1 for v in links.values())


def audit(root, catalog=CATALOG, required=BASE_NOTES):
    reports = {}
    totals = Counter()
    for lesson, (name, expected) in catalog.items():
        source = root / SUBS / name
        notes = root / NOTES / f"Хомяк-{lesson}-реплики.md"
        errors = []
        index, gaps = subtitles(read_lines(source, errors), expected, errors)
        mentions = Counter()
        valid_rows = duplicates = 0
        if notes.is_file() or lesson in required:
            mentions, valid_rows, duplicates = check_notes(notes, source, index, expected, errors)
        missing = ranges(i for i in range(1, expected + 1) if not mentions[i])
        if missing and lesson in required:
            errors.append({"kind": "baseline_coverage_regression", "ranges": missing})
        counts = dict(expected=expected, present=len(index), covered=len(mentions),
                      uncovered=expected - len(mentions), valid_rows=valid_rows,
                      duplicate_links=duplicates, duplicate_cues=sum(v > 1 for v in mentions.values()),
                      pauses=gaps["count"], pause_ms=gaps["duration_ms"],
                      pauses_ge_12s=len(gaps["ge_12s"]), errors=len(errors))
        totals.update(counts)
        reports[lesson] = dict(source=name, notes=notes.name if notes.is_file() else None,
                               counts=counts, uncovered_ranges=missing, gaps=gaps, errors=errors)
    return {"baseline": "R37", "scope": "Проверка структуры ссылок и номеров, не смысла.",
            "audio": "не проверено", "screen": "не проверено", "skill": "не оценивался",
            "gap_scope": "До конца последнего титра. Отсутствие титров не доказывает тишину.",
            "structure_ok": totals["errors"] == 0,
            "all_cues_linked_once": not (totals["errors"] or totals["uncovered"]),
            "totals": dict(totals), "lessons": reports}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--require-complete", action="store_true",
                     help="Завершить с ошибкой при любом непокрытом номере.")
    args = cli.parse_args()
    report = audit(args.root.resolve())
    sys.stdout.buffer.write((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return int(not report["structure_ok"] or (args.require_complete and not report["all_cues_linked_once"]))


if __name__ == "__main__":
    raise SystemExit(main())

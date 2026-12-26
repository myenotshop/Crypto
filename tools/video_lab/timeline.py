"""Check the start-only YouTube transcript TSV used by the internal video lab."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def seconds(stamp):
    """YouTube M:SS or H:MM:SS. Reject invalid fields rather than normalizing."""
    if not re.fullmatch(r"(?:(?:[0-9]+):[0-5][0-9]|[0-5]?[0-9]):[0-5][0-9]", stamp):
        raise ValueError(f"некорректное время {stamp!r}")
    result = 0
    for field in stamp.split(":"):
        result = result * 60 + int(field)
    return result


def read_rows(raw):
    rows = []
    text = raw.decode("utf-8-sig").replace("\r\n", "\n")
    for i, line in enumerate(text.removesuffix("\n").split("\n"), 1):
        fields = line.split("\t", 2)
        if (len(fields) != 3 or fields[0] != str(i) or not fields[2].strip()
                or "\x00" in line or "\r" in line):
            raise ValueError(f"строка {i}: проверьте номер, метку и текст")
        _, stamp, phrase = fields
        try:
            start = seconds(stamp)
        except ValueError:
            raise ValueError(f"строка {i}: некорректное время") from None
        if rows and start < rows[-1]["start_s"]:
            raise ValueError(f"строка {i}: время идёт назад")
        rows.append(dict(number=i, stamp=stamp, start_s=start, text=phrase))
    return rows


def inspect_tsv(raw, *, expected=None, digest=None, review_step=12):
    """Checks file integrity only. Starts do not imply pauses, ends or viewing."""
    if review_step <= 0:
        raise ValueError("порог должен быть положительным")
    sha = hashlib.sha256(raw).hexdigest()
    if digest is not None and digest.lower() != sha:
        raise ValueError("контрольная сумма отличается от заданной")
    rows = read_rows(raw)
    if expected is not None and len(rows) != expected:
        raise ValueError(f"ожидалось {expected} строк, прочитано {len(rows)}")
    checks = []
    for a, b in zip(rows, rows[1:]):
        step = b["start_s"] - a["start_s"]
        if step >= review_step:
            checks.append({"from_row": a["number"], "to_row": b["number"],
                           "start_difference_s": step})
    distinct = len({r["start_s"] for r in rows})
    return dict(sha256=sha, row_count=len(rows), distinct_starts=distinct,
                same_second=len(rows)-distinct, first_start=rows[0]["stamp"],
                last_start=rows[-1]["stamp"], end_s=None,
                expected_count_checked=expected is not None,
                expected_digest_checked=digest is not None,
                review_step_s=review_step, intervals_to_check=checks,
                audio_checked=False, screen_checked=False, rows=rows)


def main():
    parser = argparse.ArgumentParser(description="Видеолаборатория · проверка TSV без отправки данных")
    parser.add_argument("file", type=Path)
    parser.add_argument("--expected", type=int)
    parser.add_argument("--sha256")
    parser.add_argument("--review-step", type=int, default=12)
    args = parser.parse_args()
    try:
        report = inspect_tsv(args.file.read_bytes(), expected=args.expected,
                             digest=args.sha256, review_step=args.review_step)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    report.pop("rows")  # no raw transcript or local path in the default report
    report["interval_count"] = len(report.pop("intervals_to_check"))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

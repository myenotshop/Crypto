"""Check both local copies against a trusted original and build receipt."""
import argparse
import json
import stat

from media import IntakeError, fingerprint, local_path
from review import manifest
from speech import local


def ordinary(path):
    meta = path.lstat()
    if (not (stat.S_ISREG(meta.st_mode) or stat.S_ISDIR(meta.st_mode))
            or getattr(meta, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise IntakeError("link_or_special_file")
    if stat.S_ISDIR(meta.st_mode):
        for child in path.iterdir():
            ordinary(child)
    elif meta.st_nlink != 1:
        raise IntakeError("shared_file")


def verify(folder, original):
    root = local(folder)
    if root.name != "ready":
        raise IntakeError("not_ready")
    return check_contents(root, original)


def check_contents(root, original):
    """Also used by the builder before publication of its own stage."""
    ordinary(root)
    source = local_path(original)
    digest = fingerprint(source)
    receipt = json.loads((root / "receipt.json").read_bytes())
    if not isinstance(receipt, dict) or receipt.get("source_sha256") != digest:
        raise IntakeError("wrong_source")
    expected = receipt.get("files")
    movie = "lesson" + source.suffix.lower()
    if (not isinstance(expected, dict) or expected.get(movie) != digest or
            not {"index.html", "speech/result.json", "screen/frames.jsonl",
                 "screen/events.jsonl", "screen/screen.json"} <= expected.keys()):
        raise IntakeError("receipt_incomplete")
    for label in ("A", "B"):
        if manifest(root / label) != expected:
            raise IntakeError("changed_" + label)
    return len(expected)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Сверить две копии с квитанцией и исходным видео")
    p.add_argument("ready")
    p.add_argument("original")
    args = p.parse_args()
    try:
        count = verify(args.ready, args.original)
    except (OSError, ValueError, RecursionError) as exc:
        print("Сверка не пройдена.", str(exc) if isinstance(exc, IntakeError) else "Проверьте путь и квитанцию.")
        raise SystemExit(2)
    print(f"Совпало файлов в каждой копии — {count}. Доверие к самой квитанции проверяется отдельно.")

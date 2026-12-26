"""Check both local copies against a trusted original and build receipt."""
import argparse
import json
import stat
from pathlib import Path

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
    return check_set(root, local_path(original), ("A","B"))


def verify_single(folder, trusted):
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
    count = check_set(root,movies[0],(side,))
    if fingerprint(receipt) != trusted:
        raise IntakeError("changed_receipt")
    return side,count


def check_set(root, source, labels):
    ordinary(root)
    if {p.name for p in root.iterdir()} != {"receipt.json",*labels}:
        raise IntakeError("unexpected_contents")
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
    dirs = {parent.as_posix() for name in expected for parent in Path(name).parents
            if parent != Path(".")}
    for label in labels:
        folder = root/label
        actual = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_dir()}
        if actual != dirs or manifest(folder) != expected:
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

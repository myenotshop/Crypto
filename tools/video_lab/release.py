"""Reproducible source-only Windows pilot. Run from a pinned, trusted revision."""
import argparse
import hashlib
from pathlib import Path
import tempfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
FILES = ("СТАРТ.txt", "README.md", "Pilot.cmd", "Own.cmd", "Verify.cmd",
         "Recover.cmd", "recover.py", "pilot.py", "own.py", "reopen.py", "verify.py", "review.py", "review.html",
         "media.py", "regions.py", "screen.py", "speech.py", "timeline.py",
         "action.py", "action.html", "compare.html")
PREFIX = "Enot-Video-0.3.1/"


def payload(root):
    data = {}
    for name in FILES:
        path = root/name
        if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError("Missing or linked source: " + name)
        text = path.read_text(encoding="utf8")
        if not text.strip() or "\x00" in text:
            raise ValueError("Invalid text file: " + name)
        if path.suffix in (".cmd", ".txt"):
            text = text.replace("\n", "\r\n")
        data[PREFIX+name] = text.encode("utf8")
    return data


def validate(archive, data):
    with ZipFile(archive) as z:
        if z.namelist() != list(data) or z.comment:
            raise ValueError("Unexpected members")
        for item in z.infolist():
            if (item.extra or item.comment or item.compress_type != ZIP_STORED or
                    item.file_size != len(data[item.filename]) or
                    z.read(item) != data[item.filename]):
                raise ValueError("Release mismatch")


def package(destination, root=ROOT):
    data = payload(root)
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        temp = Path(work)/"candidate.zip"
        with ZipFile(temp, "x") as z:
            for name, content in data.items():
                member = ZipInfo(name)
                member.create_system = 0
                member.external_attr = 32
                z.writestr(member, content)
        validate(temp, data)
        raw = temp.read_bytes()
        with destination.open("xb") as out:
            out.write(raw)
    validate(destination, data)
    return hashlib.sha256(raw).hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    print(package(parser.parse_args().output))

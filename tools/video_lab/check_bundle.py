"""Offline integrity check for an extracted pilot. No project imports."""
from hashlib import sha256
from pathlib import Path

NAME = "Enot-Video-0.4-rc3-link1"
FILES = """check_bundle.py START.txt README.md Own.cmd Pilot.cmd Verify.cmd Recover.cmd
own.py url_import.py pilot.py reopen.py recover.py review.py review.html compare.html
verify.py timeline.py media.py screen.py regions.py speech.py action.py action.html""".split()


def check(root):
    def data(name):
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError(name)
        return path.read_bytes()

    expected = "".join(f"{sha256(data(n)).hexdigest()}  {n}\r\n" for n in FILES)
    if data("SHA256SUMS.txt") != expected.encode("ascii"):
        raise ValueError("SHA256SUMS.txt")


if __name__ == "__main__":
    try:
        check(Path(__file__).absolute().parent)
    except (ValueError, OSError):
        raise SystemExit("Bundle incomplete or changed. Extract the verified ZIP again.")
    print("SHA256 OK")

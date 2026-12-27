"""Build only the named runtime files from a trusted checkout, never a user folder."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

from check_bundle import FILES, NAME


def build_zip(destination):
    root = Path(__file__).resolve().parent
    payload = {}
    for name in FILES:
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(name)
        text = path.read_text(encoding="utf8")
        if not text.strip() or "\0" in text:
            raise ValueError(name)
        if name.endswith((".cmd", ".txt")):
            text = text.replace("\n", "\r\n")
        payload[name] = text.encode("utf8")
    payload["SHA256SUMS.txt"] = "".join(
        f"{sha256(data).hexdigest()}  {key}\r\n" for key, data in payload.items()
    ).encode("ascii")
    archive = Path(destination) / (NAME + ".zip")
    with ZipFile(archive, "x") as z:
        for name, data in payload.items():
            info = ZipInfo(NAME + "/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    with ZipFile(archive) as z:
        if z.namelist() != [NAME + "/" + n for n in payload] or any(
                z.read(NAME + "/" + n) != data for n, data in payload.items()):
            raise ValueError("archive mismatch")
    return archive


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python pack_pilot.py <existing output directory>")
    result = build_zip(sys.argv[1])
    print(sha256(result.read_bytes()).hexdigest(), result.name)

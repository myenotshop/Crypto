import os, sqlite3, shutil, tempfile, gzip, hashlib, time
from pathlib import Path

# One consistent WAL read transaction. Keep the previous snapshot until verification.
os.umask(0o077)
src = sqlite3.connect("file:flow.sqlite?mode=ro", uri=True)
src.execute("BEGIN")
size = src.execute("PRAGMA page_count").fetchone()[0] * src.execute("PRAGMA page_size").fetchone()[0]
reserve = 6 * 1024**3
if shutil.disk_usage(".").free < 2*size + reserve:
    raise RuntimeError("Insufficient backup space")
def progress(status, left, total):
    if shutil.disk_usage(".").free < size + reserve:
        raise RuntimeError("Reserve reached")
with tempfile.TemporaryDirectory(dir=".") as d:
    db = Path(d)/"copy.sqlite"
    dest = sqlite3.connect(db)
    src.backup(dest, pages=4096, progress=progress)
    src.close()
    if dest.execute("PRAGMA quick_check").fetchall()!=[("ok",)]:
        raise RuntimeError("Integrity failure")
    if dest.execute("SELECT count(distinct k) FROM trades").fetchone()[0]!=12:
        raise RuntimeError("Missing series")
    dest.close()
    out = Path(d)/"flow.sqlite.gz"
    with db.open("rb") as f, gzip.open(out,"wb",compresslevel=1) as z:
        shutil.copyfileobj(f,z,1024**2)
    with gzip.open(out,"rb") as z, db.open("rb") as f:
        if hashlib.file_digest(z,"sha256").digest()!=hashlib.file_digest(f,"sha256").digest():
            raise RuntimeError("Compressed snapshot mismatch")
    with out.open("rb") as f:
        os.fsync(f.fileno())
    os.replace(out,"flow.sqlite.gz")
    print("Verified",size,"bytes at",int(time.time()))

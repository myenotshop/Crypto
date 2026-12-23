"""One-off VPS observation. No restart, checkpoint or changes to service settings."""
import argparse
import contextlib
import json
import shutil
import sqlite3
import time
from pathlib import Path

GIB = 1024**3


def measure(folder):
    src = (folder/'flow.sqlite').resolve(strict=True)
    with contextlib.closing(sqlite3.connect(src.as_uri()+'?mode=ro', uri=True, timeout=2)) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('BEGIN')
        logical = db.execute('PRAGMA page_count').fetchone()[0]*db.execute('PRAGMA page_size').fetchone()[0]
        heartbeat = db.execute("SELECT at FROM health WHERE kind='health' ORDER BY rowid DESC LIMIT 1").fetchone()
        journal = db.execute('PRAGMA journal_mode').fetchone()[0]
    files = {}
    for suffix in ('','-wal','-shm','.gz'):
        path = src.with_name(src.name+suffix)
        try:
            st = path.stat()
        except FileNotFoundError:
            files[path.name] = None
        else:
            files[path.name] = dict(bytes=st.st_size, modified_s=st.st_mtime,
                                    allocated_bytes=st.st_blocks*512 if hasattr(st,'st_blocks') else None)
    free = shutil.disk_usage(src.parent).free
    now = int(time.time()*1000)
    margin = free-2*logical-6*GIB
    return dict(at_ms=now, heartbeat_age_ms=now-heartbeat[0] if heartbeat else None,
                journal=journal, files=files, free_bytes=free, logical_bytes=logical,
                backup_margin_bytes=margin, passes_initial_space_check=margin>=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    print(json.dumps(measure(parser.parse_args().folder),indent=2))

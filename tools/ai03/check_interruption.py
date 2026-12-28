"""Kill only a child of this open SIM/M1 test on a disposable history."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import sqlite3
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_log_keys as keys

sim = keys.sim


def interrupt(root, where):
    original = sim.journal.append

    def interrupted(db, ep, packet):
        if where == 'between' and ep == 'h-crossed':
            os._exit(73)  # four primary replies and four complete events
        item = original(db, ep, packet)
        if where == 'orphan' and ep == 'h-saved9':
            os._exit(73)  # the fourth primary has committed, its event has not
        return item

    sim.journal.append = interrupted
    sim.tick(root, 11)
    raise AssertionError('child did not stop')


def state(root):
    return {f.name:f.read_bytes() for f in root.iterdir()}


def inspect(source, before):
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        for where in ('between','orphan'):
            root = base/where
            keys.prior(source, root)
            result = subprocess.run([sys.executable,'-I','-B',__file__,where,str(root)],
                                    capture_output=True, timeout=20)
            assert result.returncode == 73, result.stderr
            db = sqlite3.connect((root/'reader.db').resolve().as_uri()+'?mode=ro',uri=True)
            try:
                count, = db.execute('SELECT count(*) FROM log WHERE t=11').fetchone()
            finally:
                db.close()
            events = (root/'events-11').read_text().splitlines()
            assert count == 4 and len(events) == (4 if where == 'between' else 3)
            assert not (root/'log-11').exists()
            saved = state(root)
            keys.rejected(keys.run(root,True), 'cut output already exists')
            assert state(root) == saved
            print(where, count, len(events), 'ordinary restart refused')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    sys.addaudithook(sim.a.offline)
    op, path = sys.argv[1:]
    if op in ('between','orphan'):
        interrupt(Path(path),op)
    else:
        assert op in ('before','after')
        inspect(Path(path),op == 'before')

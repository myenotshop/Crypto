"""Open SIM/M1 only. Resume from a complete SQLite snapshot with defective evidence."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_log_keys as keys

sim, encode = keys.sim, keys.encode


def snapshot(root):
    return {p.name:p.read_bytes() for p in root.iterdir()}


def history(source, root):
    keys.prior(source, root)
    for t in range(8,11):
        for stem in ('events','log'):
            shutil.copyfile(source/f'{stem}-{t}', root/f'{stem}-{t}')


def event(root, t, ep, change):
    path = root/f'events-{t}'
    events = [json.loads(line) for line in path.read_text().splitlines()]
    row, = [e for e in events if e['ep'] == ep]
    change(row)
    path.write_text(''.join(encode(e)+'\n' for e in events))


def stale(root, t):
    # Simulate one receipt created under an older rule with its OWN matching
    # export and event fingerprint. No primary action is changed.
    ep = 'h-saved9'
    db = sqlite3.connect(root/'reader.db')
    try:
        raw, = db.execute('SELECT record FROM log WHERE ep=? AND t=?',(ep,t)).fetchone()
        row = json.loads(raw)
        row['answer']['version'] = '1.0'
        with db:
            db.execute('UPDATE log SET record=? WHERE ep=? AND t=?',(encode(row),ep,t))
        for path in root.glob('log-*'):
            if int(path.name.split('-')[1]) >= t:
                data = path.read_text()
                assert data.count(raw) == 1
                path.write_text(data.replace(raw, encode(row)))
        event(root,t,ep,lambda e: e.update(first=sim.a.digest(row)))
    finally:
        db.close()


def count_new(root):
    db = sqlite3.connect((root/'reader.db').resolve().as_uri()+'?mode=ro', uri=True)
    try:
        return db.execute('SELECT count(*) FROM log WHERE t=11').fetchone()[0]
    finally:
        db.close()


def inspect(source, before):
    baseline = snapshot(source)
    clean = keys.run(source)
    assert clean.returncode == 0, clean.stderr
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        old = base/'stale'
        shutil.copytree(source, old)
        stale(old,8)
        result = keys.run(old)
        if before:
            assert result.returncode == 0 and result.stdout == clean.stdout
        else:
            keys.rejected(result, 'incompatible decision version')
        print('old rule in first cut', 'accepted' if before else 'blocked')

        for case in ('missing_mode','old_last'):
            root = base/case
            history(source,root)
            if case == 'missing_mode':
                event(root,9,'l-saved5',lambda e: e['actions'].pop('bound/B'))
            else:
                stale(root,10)
            saved = snapshot(root)
            result = keys.run(root, True)
            n = count_new(root)
            if before and case == 'missing_mode':
                assert result.returncode == 0 and n == 14, result.stderr
                assert keys.run(root).returncode != 0
            elif before:
                keys.rejected(result, 'version changed')
                assert n == 3 and (root/'events-11').exists()
            else:
                keys.rejected(result, 'incomplete or unexpected modes' if case == 'missing_mode'
                              else 'incompatible decision version')
                assert n == 0 and snapshot(root) == saved
            print(case, 'new decisions', n)
    assert snapshot(source) == baseline


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    sys.addaudithook(sim.a.offline)
    version, folder = sys.argv[1:]
    assert version in ('before','after')
    inspect(Path(folder), version == 'before')

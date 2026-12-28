"""Open AI03 regression. Change SQLite lookup keys on disposable copies only."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import sqlite3
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_access as sim

journal = sim.journal
encode = sim.c.encode


def run(root, resume=False):
    args = ['tick', str(root), '11'] if resume else ['read', str(root)]
    return subprocess.run([sys.executable, '-I', '-B', sim.__file__, *args],
                          capture_output=True, text=True, timeout=30)


def damage(root, ep, field, value):
    db = sqlite3.connect(root/'reader.db')
    try:
        original = journal.export(db)
        with db:
            sql = {'ep':'UPDATE log SET ep=? WHERE ep=? AND t=9',
                   't':'UPDATE log SET t=? WHERE ep=? AND t=9'}[field]
            assert db.execute(sql, (value,ep)).rowcount == 1
        assert journal.export(db) == original
    finally:
        db.close()


def prior(source, root):
    root.mkdir()
    for t in range(8,11):
        for stem in ('events','log'):
            shutil.copyfile(source/f'{stem}-{t}', root/f'{stem}-{t}')
    db = journal.open_db(root/'reader.db')
    try:
        with db:
            for s in (root/'log-10').read_text().splitlines():
                row = json.loads(s)
                db.execute('INSERT INTO log VALUES (?,?,?)',(row['ep'],row['input']['t'],s))
        assert journal.export(db) == (root/'log-10').read_text()
    finally:
        db.close()


def rejected(result, reason='journal key mismatch'):
    assert result.returncode != 0 and not result.stdout
    assert result.stderr.splitlines()[-1] == 'ValueError: '+reason, result.stderr


def previous(folder):
    item, = [r for r in map(json.loads,(folder/'log-11').read_text().splitlines())
             if r['ep']=='h-saved5' and r['input']['t']==11]
    return item['previous_pair_t']


def inspect(source, before):
    clean = run(source)
    assert clean.returncode == 0 and len(clean.stdout.splitlines()) == 57
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        for side in 'hl':
            ep = side+'-saved5'
            for field, value in [('ep','unrelated'),('t',7),('t',9.5),('ep',None)]:
                root = base/'copy'
                shutil.copytree(source, root)
                damage(root, ep, field, value)
                result = run(root)
                if before:
                    assert result.returncode == 0 and result.stdout == clean.stdout
                else:
                    rejected(result)
                print(encode([ep,field,value,'accepted' if before else 'blocked']))
                shutil.rmtree(root)

        # Slot 9 contains the first mark. Slot 10 is still present and valid.
        root = base/'resume'
        prior(source, root)
        damage(root,'h-saved5','ep','unrelated')
        snapshot = (root/'reader.db').read_bytes()
        result = run(root, True)
        if before:
            assert result.returncode == 0, result.stderr
            assert previous(source) == [['h',2,7,9]]
            assert previous(root) == [['h',2,7,10]]
            print('first mark moved from 9 to 10')
        else:
            rejected(result)
            assert (root/'reader.db').read_bytes() == snapshot
            assert not (root/'events-11').exists() and not (root/'log-11').exists()
            print('resume blocked before writing')
            # Restore only the trusted prefix in a separate directory.
            fixed = base/'recovered'
            prior(source, fixed)
            result = run(fixed, True)
            assert result.returncode == 0, result.stderr
            for path in ('log-11','events-11'):
                assert (fixed/path).read_bytes() == (source/path).read_bytes()
            print('clean prefix reproduced the original cut')

        # The DB and its last export can agree and still omit one planned cut.
        partial = base/'partial'
        prior(source, partial)
        db = sqlite3.connect(partial/'reader.db')
        try:
            with db:
                assert db.execute('DELETE FROM log WHERE ep=? AND t=9',
                                  ('h-saved5',)).rowcount == 1
            (partial/'log-10').write_text(journal.export(db))
        finally:
            db.close()
        snapshot = (partial/'reader.db').read_bytes()
        result = run(partial, True)
        if before:
            assert result.returncode == 0, result.stderr
            assert previous(partial) == [['h',2,7,10]]
            print('matching incomplete export also moved first mark to 10')
        else:
            rejected(result, 'incomplete journal')
            assert (partial/'reader.db').read_bytes() == snapshot
            assert not (partial/'events-11').exists() and not (partial/'log-11').exists()
            print('incomplete history blocked before writing')

            for scenario, reason in [('extra', 'unexpected or repeated cut'),
                                     ('missing', 'missing journal'),
                                     ('different', 'journal differs from prior export')]:
                target = base/scenario
                prior(source, target)
                if scenario == 'extra':
                    db = sqlite3.connect(target/'reader.db')
                    try:
                        row = json.loads((source/'log-11').read_text().splitlines()[-1])
                        with db:
                            db.execute('INSERT INTO log VALUES (?,?,?)',
                                       (row['ep'], 11, encode(row)))
                        (target/'log-10').write_text(journal.export(db))
                    finally:
                        db.close()
                elif scenario == 'missing':
                    (target/'reader.db').unlink()
                else:
                    shutil.copyfile(source/'log-9', target/'log-10')
                snapshot = {f.name:f.read_bytes() for f in target.iterdir()}
                rejected(run(target, True), reason)
                assert snapshot == {f.name:f.read_bytes() for f in target.iterdir()}
                print(scenario, 'blocked without writes')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    sys.addaudithook(sim.a.offline)
    version, folder = sys.argv[1:]
    assert version in ('before','after')
    inspect(Path(folder), version == 'before')

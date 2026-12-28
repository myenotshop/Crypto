"""Open AI03 only. Simulate a journal rebuilt with incompatible columns."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import shutil
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_log_keys as keys
from check_interruption import state

sim = keys.sim


def rebuild(root, schema):
    db = sqlite3.connect(root/'reader.db')
    try:
        original = sim.journal.export(db)
        with db:
            db.execute('ALTER TABLE log RENAME TO old')
            db.execute('CREATE TABLE log (' + schema + ')')
            db.execute('INSERT INTO log(ep,t,record) SELECT ep,t,record FROM old ORDER BY rowid')
            db.execute('DROP TABLE old')
        assert sim.journal.export(db) == original
    finally:
        db.close()


def partial(source, root):
    keys.prior(source, root)
    events = (source/'events-11').read_bytes().splitlines(keepends=True)
    (root/'events-11').write_bytes(b''.join(events[:-1]))
    db = sqlite3.connect(root/'reader.db')
    try:
        with db:
            for raw in (source/'log-11').read_text().splitlines()[-14:-1]:
                row = json.loads(raw)
                db.execute('INSERT INTO log VALUES (?,?,?)', (row['ep'], 11, raw))
    finally:
        db.close()


def trial(source, base, name, schema, before):
    full, prior, part, out = (base/x for x in ('full', 'prior', 'part', 'out'))
    shutil.copytree(source, full)
    keys.prior(source, prior)
    partial(source, part)
    for folder in (full, prior, part):
        rebuild(folder, schema)
    frozen = [state(p) for p in (full, prior, part)]
    read = keys.run(full)
    if before:
        assert read.returncode == 0 and read.stdout == keys.run(source).stdout
    else:
        keys.rejected(read, 'incompatible journal schema')
        keys.rejected(keys.run(prior, True), 'incompatible journal schema')
    with patch.object(sim.journal, 'answer', wraps=sim.journal.answer) as answer:
        try:
            sim.recover(part, out, 11)
        except ValueError as error:
            if before:
                assert str(error) == 'journal key mismatch' and answer.call_count == 1
                db = sqlite3.connect((out/'reader.db').as_uri()+'?mode=ro', uri=True)
                try:
                    ep, t, raw = db.execute('SELECT ep,t,record FROM log ORDER BY rowid DESC LIMIT 1').fetchone()
                finally:
                    db.close()
                assert (ep, t) == ('11', 'l-near') and json.loads(raw)['ep'] == 'l-near'
                print(name, 'read passed, answer calls 1, wrong keys', ep, t)
            else:
                assert str(error) == 'incompatible journal schema'
                assert answer.call_count == 0 and not out.exists()
                print(name, 'read, tick, recover blocked, answer calls 0')
        else:
            raise AssertionError('unexpected continuation')
    assert frozen == [state(p) for p in (full, prior, part)]


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    sys.addaudithook(sim.a.offline)
    version, folder = sys.argv[1:]
    assert version in ('before', 'after')
    source = Path(folder).resolve()
    assert keys.run(source).returncode == 0
    cases = [('swapped', 't INTEGER, ep TEXT, record TEXT NOT NULL, PRIMARY KEY(ep,t)')]
    if version == 'after':
        cases.extend([
            ('missing_key', 'ep TEXT, t INTEGER, record TEXT NOT NULL'),
            ('extra_field', 'ep TEXT, t INTEGER, record TEXT NOT NULL, tag TEXT, PRIMARY KEY(ep,t)'),
            ('nullable', 'ep TEXT, t INTEGER, record TEXT, PRIMARY KEY(ep,t)'),
        ])
    for name, schema in cases:
        with TemporaryDirectory() as tmp:
            trial(source, Path(tmp), name, schema, version == 'before')

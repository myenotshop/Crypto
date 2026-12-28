"""Kill only a child of this open SIM/M1 test on a disposable history."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import json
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


def reject(root, target):
    saved = state(root)
    try:
        sim.recover(root, target, 11)
    except (ValueError, AssertionError):
        assert not target.exists() and state(root) == saved
    else:
        raise AssertionError('invalid cut accepted')


def finish(source, root, target, completed):
    from unittest.mock import patch
    import strict_advisors as strict
    original = state(root)
    with patch.object(sim.journal, 'answer', wraps=sim.journal.answer) as answer, \
            patch.object(strict, 'consult', wraps=strict.consult) as consult, \
            patch.object(sim.journal, 'append', wraps=sim.journal.append) as append:
        sim.recover(root, target, 11)
        assert [call.args[1] for call in append.call_args_list] == list(sim.ORDER[completed:])
        assert answer.call_count == 14-completed
        assert consult.call_count == 4*(14-completed)
        print('retained', completed, 'new', answer.call_count, 'mode calls', consult.call_count)
    assert state(root) == original
    for filename in ('log-11','events-11'):
        assert (target/filename).read_bytes() == (source/filename).read_bytes()
    expected, actual = keys.run(source), keys.run(target)
    assert expected.returncode == actual.returncode == 0 and expected.stdout == actual.stdout
    saved = state(target)
    try:
        sim.recover(root, target, 11)
    except ValueError:
        assert saved == state(target)
    else:
        raise AssertionError('reused target')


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
        if before:
            return
        finish(source, base/'between', base/'continued', 4)
        reject(base/'orphan', base/'blocked')
        print('orphan blocked')
        # Completed events with no final export require no rule or advisor calls.
        full = base/'all'
        shutil.copytree(source, full)
        (full/'log-11').unlink()
        finish(source, full, base/'exported', 14)
        for name in ('cut_line','no_mode','reordered','wrong_cut','old_version'):
            root = base/name
            shutil.copytree(base/'between',root)
            path = root/'events-11'
            rows = [json.loads(s) for s in path.read_text().splitlines()]
            if name == 'no_mode':
                del rows[-1]['actions']['bound/AB']
            elif name == 'reordered':
                rows.reverse()
            elif name == 'wrong_cut':
                rows[-1]['t'] = 10
            elif name == 'old_version':
                db = sqlite3.connect(root/'reader.db')
                try:
                    with db:
                        ep = rows[-1]['ep']
                        raw, = db.execute('SELECT record FROM log WHERE ep=? AND t=11',(ep,)).fetchone()
                        entry = json.loads(raw)
                        entry['answer']['version'] = '1.0'
                        rows[-1]['first'] = sim.a.digest(entry)
                        db.execute('UPDATE log SET record=? WHERE ep=? AND t=11',(sim.c.encode(entry),ep))
                finally:
                    db.close()
            text = ''.join(sim.c.encode(r)+'\n' for r in rows)
            path.write_text(text[:-3] if name == 'cut_line' else text)
            reject(root,base/'blocked')
            print(name, 'blocked')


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

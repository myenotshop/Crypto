"""Open SIM/M1 only. Alter event copies, never the original SQLite decisions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_access as experiment

encode = experiment.c.encode


def run(folder):
    return subprocess.run([sys.executable, '-I', '-B', experiment.__file__, 'read', str(folder)],
                          capture_output=True, text=True, timeout=15)


def changes(original):
    row = json.loads(original)
    actions = row['actions']
    ep, saved, raw = row['delivery']
    assert ep == row['ep'] and saved == 5
    yield 'no_modes', encode(dict(row, actions={}))
    for mode in actions:
        fewer = {k:v for k,v in actions.items() if k != mode}
        yield 'missing_'+mode, encode(dict(row, actions=fewer))
    yield 'extra_mode', encode(dict(row, actions=dict(actions, unexpected=actions['off'])))
    yield 'duplicate_mode', original.replace('"off":', '"off":"abstain","off":')
    yield 'no_delivery', encode(dict(row, delivery=None))
    yield 'wrong_episode', encode(dict(row, delivery=['other',saved,raw]))
    changed = encode(dict(json.loads(raw), c=501))
    assert changed != raw
    yield 'changed_close', encode(dict(row, delivery=[ep,saved,changed]))
    yield 'extra_part', encode(dict(row, delivery=[ep,saved,raw,0]))
    yield 'float_time', encode(dict(row, t=float(row['t'])))
    yield 'float_calls', encode(dict(row, calls=float(row['calls'])))
    yield 'extra_field', encode(dict(row, obsolete=True))


def inspect(source, before):
    clean = run(source)
    assert clean.returncode == 0 and len(clean.stdout.splitlines()) == 57
    tested = 0
    with TemporaryDirectory() as tmp:
        root = Path(tmp)/'copy'
        shutil.copytree(source, root)
        for side, t in [('h',9), ('l',11)]:
            path = root/f'events-{t}'
            previous = path.read_bytes()
            rows = previous.decode().splitlines()
            i, = [j for j,s in enumerate(rows) if json.loads(s)['ep'] == side+'-saved5']
            for name, changed in changes(rows[i]):
                assert changed != rows[i]
                modified = rows.copy()
                modified[i] = changed
                path.write_text('\n'.join(modified)+'\n')
                result = run(root)
                if before:
                    assert result.returncode == 0, (name, result.stderr)
                else:
                    assert result.returncode != 0 and not result.stdout, (name, result.stdout[:80])
                    assert 'ValueError' in result.stderr, (name, result.stderr)
                tested += 1
                print(encode([side,t,name,'accepted' if before else 'blocked']))
            path.write_bytes(previous)
            recovered = run(root)
            assert recovered.returncode == 0 and recovered.stdout == clean.stdout
        assert (root/'reader.db').read_bytes() == (source/'reader.db').read_bytes()
    assert tested == 28
    print(encode(dict(tested=tested, recovered=2)))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    sys.addaudithook(experiment.a.offline)
    version, folder = sys.argv[1:]
    assert version in ('before','after')
    inspect(Path(folder), version == 'before')

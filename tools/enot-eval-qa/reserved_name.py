"""Single-writer synthetic duplicate-name matrix with a fresh process per read."""
from datetime import datetime
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d


def inventory(home):
    return {x.relative_to(home): (x.read_bytes(), x.stat().st_mtime_ns) if x.is_file() else None
            for x in home.rglob('*')}


def check(home, name, neighbour, mask):
    s = d.Episodes(home)
    with patch.object(d.case, '_world') as future, patch.object(d.case, 'reveal') as engine:
        try:
            result = s.read(name)[1]
        except ValueError as exc:
            assert mask not in (0, 7)
            print(mask, str(exc), flush=True)
        else:
            assert mask in (0, 7) and bool(result) == (mask == 7)
        if mask:
            try:
                s.reveal(name)
            except ValueError:
                pass
            else:
                raise AssertionError('second disclosure')
        future.assert_not_called()
        engine.assert_not_called()
    for key in ([neighbour] if mask else [neighbour, name]):
        assert s.read(key)[1] is None
        assert s.reveal(key)
        try:
            s.reveal(key)
        except ValueError:
            pass
        else:
            raise AssertionError('repeat')


def run(root):
    seed = d.Episodes(root/'seed')
    name, neighbour = seed.new(), seed.new()
    seed.reveal(name)
    for mask in range(8):
        home = root/str(mask)
        shutil.copytree(seed.home, home)
        s = d.Episodes(home)
        if mask:
            for bit, index in enumerate((s.sessions, s.receipts, s.disclosures)):
                if not (mask & (1 << bit)):
                    shutil.rmtree(index/name)
        before = inventory(home)
        with patch.object(d, 'datetime') as clock, patch.object(d, 'uuid') as ids:
            clock.now.return_value = datetime.strptime(name[:15], '%Y%m%d-%H%M%S')
            ids.uuid4.return_value.hex = (name[-10:] if mask else '0123456789') + '0'*22
            try:
                key = s.new()
            except FileExistsError:
                assert mask
                ok = False
                key = name
            else:
                ok = True
                assert (key == name) == bool(mask)
        after = inventory(home)
        added = after.keys() - before.keys()
        assert all(after[p] == v for p, v in before.items())
        files = sum(after[p] is not None for p in added)
        print(mask, ok, len(added), files, flush=True)
        if mask and sys.argv[2] == 'fixed':
            assert not ok and not added
        elif mask:
            assert ok == (mask == 4)
            if mask in (1, 5):
                assert added == {Path('receipts')/name}
            elif mask != 4:
                assert not added
        subprocess.check_call([sys.executable, '-I', '-B', __file__, *sys.argv[1:],
                               str(home), key, neighbour, str(mask)])


if __name__ == '__main__':
    assert __debug__ and sys.argv[2] in ('original', 'fixed')
    if len(sys.argv) > 3:
        check(Path(sys.argv[3]), sys.argv[4], sys.argv[5], int(sys.argv[6]))
    else:
        with TemporaryDirectory() as tmp:
            run(Path(tmp))


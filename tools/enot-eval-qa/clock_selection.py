"""Compare selection before and after the explicit-choice UI change (Linux)."""
from datetime import datetime
import json
from pathlib import Path
from subprocess import check_call
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d

cases = [
    ('100000a 1000015 1000020', 2),
    ('100000f 1000008 1000000', 0),
    ('1000000 0959005 090000a', 0),
    ('0959590 100000f 1000000', 1),
]


def tree(home):
    return {p.relative_to(home): (p.read_bytes(), p.stat().st_mtime_ns)
            for p in home.rglob('*') if p.is_file()}


def run(home, row, create):
    source, first = cases[row]
    names = ['20261227-' + x[:6] + '-' + x[-1]*10 for x in source.split()]
    s = d.Episodes(home)
    w = d.Window.__new__(d.Window)
    w.store, w.active, w.shown_pin = s, None, None
    w.picker, w.body, w.label, w.canvas, w.show_button, w.draw = [Mock() for _ in range(6)]
    w.body.winfo_children.return_value = []
    w.picker.get.return_value = ''
    w.picker.set.side_effect = lambda name: setattr(w.picker.get, 'return_value', name)
    assert w.refresh()
    if create:
        for i, name in enumerate(names):
            with patch.object(d, 'datetime') as clock, patch.object(d, 'uuid') as ids:
                clock.now.return_value = datetime.strptime(name[:15], '%Y%m%d-%H%M%S')
                ids.uuid4.return_value.hex = name[-1]*32
                w.new()
            assert w.active == w.picker.get() == name
            if i == 0:
                w.reveal()
                assert s.read(name)[1]
        return
    old = tree(home)
    assert w.active is None and s.names()[0] == names[first]
    fixed = sys.argv[2] == 'explicit'
    initial = '' if fixed else names[first]
    for _ in range(3):
        assert w.refresh() and w.picker.get() == initial
    w.open()
    if fixed:
        assert not w.active and not w.shown_pin
        w.draw.assert_not_called()
        w.show_button.configure.assert_called_with(state='disabled')
        with patch.object(d.case, '_world') as future:
            w.reveal()
            future.assert_not_called()
    else:
        assert w.active == initial and bool(w.draw.call_args.args[1]) == (first == 0)
    for i, name in enumerate(names):
        w.picker.set(name)
        w.clear()
        w.open()
        assert w.refresh() and w.active == w.picker.get() == name
        pin, result = w.draw.call_args.args[:2]
        seal = json.loads((s.receipts/name/'plan').read_bytes())
        assert seal[0] == pin and seal[-1] == name
        assert bool(result) == (i == 0)
        w.show_button.configure.assert_called_with(state='disabled' if result else 'normal')
    assert tree(home) == old
    target = 2 if fixed else first
    w.picker.set(names[target])
    w.open()
    if target:
        w.reveal()
        assert s.read(names[target])[1]
    after = tree(home)
    assert all(after[k] == v for k, v in old.items())
    assert {p.parts[1] for p in after.keys() - old.keys()} == ({names[target]} if target else set())
    print(row, 'initial', initial or 'none', 'outcomes',
          [i for i,n in enumerate(names) if s.read(n)[1]])


if __name__ == '__main__':
    assert __debug__ and sys.argv[2] in ('explicit', 'legacy')
    if len(sys.argv) > 3:
        run(Path(sys.argv[3]), int(sys.argv[4]), sys.argv[5] == 'make')
    else:
        for row in range(len(cases)):
            with TemporaryDirectory() as tmp:
                for action in ('make', 'check'):
                    check_call([sys.executable, '-I', '-B', __file__, *sys.argv[1:],
                                tmp, str(row), action])


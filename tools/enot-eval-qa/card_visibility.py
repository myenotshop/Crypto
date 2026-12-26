"""Headless UI01 widget and account checks. No assertion about rendered pixels."""
from itertools import permutations
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d

c = d.case
KINDS = ("demo", "dip", "mid-gap-b", "plan")


def prepare(s, kind):
    name = s.new()
    if kind == "plan":
        return name
    path = c._world("mid-gap-b" if kind == "mid-gap-b" else "demo")
    if kind == "dip":
        tape = path["messages"][c.A]
        for row in tape[4:]:
            row["seq" if row["kind"] == "trade" else "last_seq"] += 1
        tape[4:4] = [dict(tape[0], seq=2, price=30, event_ms=c.D+14999, received_ms=c.D+15000),
                     dict(tape[1], last_seq=2, through_ms=c.D+15000, received_ms=c.D+15500)]
    with patch.object(c, "_world", return_value=path):
        s.reveal(name)
    return name


class Node:
    def __init__(self, parent=None, **options):
        self.parent, self.children, self.options = parent, [], options
        self.placed = False
        if parent:
            parent.children.append(self)

    def destroy(self):
        self.parent.children.remove(self)

    def winfo_children(self):
        return list(self.children)

    def pack(self, **options):
        self.placed = True

    grid = pack

    def bind(self, event, callback):
        if "text" in self.options:
            for width in (200, 340, 700):
                callback(Mock(width=width))
                assert self.options["wraplength"] == width-10

    def configure(self, **kw):
        self.options.update(kw)

    def cget(self, key):
        return self.options[key]

    winfo_pixels = staticmethod(int)
    columnconfigure = staticmethod(lambda *a, **k: None)

    def labels(self):
        if self.parent and not self.placed:
            return []
        if "text" in self.options:
            return [self.options["text"]]
        return [s for node in self.children for s in node.labels()]


def inspect(w, name, kind):
    w.picker.get.return_value = name
    w.selected(None)
    assert len(w.body.labels()) == 1 and "Открыть прежний" in w.body.labels()[0]
    w.open()
    assert w.active == name
    grids = [f for f in w.body.children if len(f.children) == 3]
    lines = w.body.labels()
    if kind == "plan":
        assert len(grids) == 1 and "Раскрыть" in lines[-1]
        assert not any("уровень отмены" in s or "Просадка" in s or "Нет оценки" in s for s in lines)
        return
    assert len(grids) == 2 and "Один пример не доказывает прибыльность" in lines[-1]
    a, b, hold = [p.labels() for p in grids[-1].children]
    assert a[0].startswith("Енот") and b[0] == "Лидер оборота" and hold[0] == "Полный отказ"
    assert "TEST-A#1 · уровень отмены 40" in a and "TEST-B#1 · уровень отмены 50" in b
    assert "уровень отмены" not in str(hold) and "Просадка 0 · шаг 10 с" in hold
    grid = "Просадка 9 · шаг 10 с"
    assert grid in a and "≥ 31" not in str(b+hold)
    if kind == "dip":
        assert a[a.index(grid)-1] == "Просадка с учётом движения между шагами ≥ 31"
        assert "Цена 30" in a and "Событие +14999 мс · получено +15000 мс" in a
    else:
        assert "Минимум наблюдений 52" in a and "≥ 31" not in str(a)
    gaps = [s for s in lines if s.startswith("Нет оценки")]
    if kind == "mid-gap-b":
        assert gaps == ["Нет оценки TEST-B#1 в +20 с · пропуск в ленте"] and gaps[0] in b
        assert "Просадка от 8 · верх неизвестен · шаг 10 с" in b
    else:
        assert not gaps and grid in b and "Минимум наблюдений 63" in b


def verify(home, names):
    w = d.Window.__new__(d.Window)
    w.body, w.picker, w.canvas, w.show_button = Node(bg=d.PAPER), Mock(), Mock(), Mock()
    w.tk = Mock(Label=Node, Frame=Node, Canvas=Node)
    w.store, w.active, w.has_episodes = d.Episodes(home), None, True
    old = d.inventory(w.store.home)
    count = 0
    with patch("tkinter.font.Font") as font, patch.object(c, "_world") as future:
        font.return_value.metrics.return_value = 18
        font.return_value.measure.return_value = 36
        for first, second in permutations(zip(names, KINDS), 2):
            inspect(w, *first)
            inspect(w, *second)
            count += 1
        if len(names) == 6:
            for i in (4, 5, 4, 3, 0):
                w.picker.get.return_value = names[i]
                w.selected(None)
                assert len(w.body.labels()) == 1
                w.open()
                assert w.active == names[i]
                labels = w.body.labels()
                assert ("Енот с резервом · один раунд" in labels) == (i == 4)
                assert ("Остаток 101 · комиссии 0 · Просадка 0" in labels) == (i == 4)
                assert any("Возможны два исхода" in line for line in labels) == (i == 5)
                assert sum(" − " in line for line in labels) == (3 if i in (4, 0) else 0)
            print("reserve → unconfirmed → reserve → plan → demo OK")
        future.assert_not_called()
    assert count == 12 and old == d.inventory(w.store.home)
    print("12 transitions, 24 opens, 3 wrap widths, unchanged profile")


if __name__ == "__main__":
    assert __debug__
    if len(sys.argv) == 2 or sys.argv[2] == "--reserve":
        with TemporaryDirectory() as folder:
            store = d.Episodes(Path(folder)/"profile")
            names = [prepare(store, kind) for kind in KINDS]
            if len(sys.argv) == 3:
                prepare_case = c.prepare
                for mode in ("late-entry", "unconfirmed"):
                    with patch.object(c, "prepare", lambda root: prepare_case(root, mode)):
                        names.append(prepare(store, "demo"))
            subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], str(store.home),
                            *names], check=True)
    else:
        verify(sys.argv[2], sys.argv[3:])

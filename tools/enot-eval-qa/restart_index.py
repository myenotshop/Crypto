"""Offline restart check. Real window controller, simulated Tk widgets and event queue."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d


def inspect(store, expected):
    queue, widgets = [], []
    def widget(*args, **kw):
        node = MagicMock()
        node.get.return_value = ""
        node.options = kw
        node.configure.side_effect = lambda **opts: kw.update(opts)
        node.after.side_effect = lambda delay, callback: queue.append(callback)
        widgets.append(node)
        return node

    def visible():
        return [w.options.get("text", "") for w in widgets]

    with patch.multiple(tk, **{k: widget for k in ("Canvas","Button","Label","Frame")}), \
            patch.multiple(ttk, Combobox=widget, Scrollbar=widget):
        w = d.Window(MagicMock(), store)
        assert w.active is None and w.shown_pin is None
        assert w.picker.options["values"] == store.names()
        assert not w.picker.set.called
        if "--baseline" in sys.argv:
            assert not queue
            assert all(n not in str(visible()) for n in expected)
            print("names only", len(expected))
        else:
            assert len(queue) == 1
            for _ in expected:
                queue.pop(0)()
            assert not queue
            for name, status in expected.items():
                row, = [s for s in visible() if name in s]
                print(row)
                assert status in row
            summary, = [s for s in visible() if s.startswith("В очереди ")]
            assert "В очереди 0" in summary and f"всего {len(expected)}" in summary
            for status in ("Открыто", "Неизвестно", "Закрыто", "Не проверено"):
                assert f"{status.lower()} {list(expected.values()).count(status)}" in summary
            assert w.active is None and w.shown_pin is None
            assert w.show_button.options["state"] == "disabled"


def stamp(root):
    return d.inventory(root), {p: p.stat().st_mtime_ns for p in root.rglob("*")}


def run(root):
    c = d.case
    s = d.Episodes(root)
    expected = {}
    truths = {}
    prepare = c.prepare
    for mode, world, states, status in (
            ("held", "demo", ("withheld", "closed"), "Открыто"),
            ("held-b", "demo", ("closed", "withheld"), "Открыто"),
            ("normal", "gap", ("missing_exit", "closed"), "Неизвестно"),
            ("normal", "demo", ("closed", "closed"), "Закрыто")):
        with patch.object(c, "prepare", lambda p: prepare(p, mode)):
            name = s.new()
        with patch.object(c, "_world", return_value=c._world(world)):
            s.reveal(name)
        truths[name] = states
        expected[name] = status
    first = next(iter(expected))
    folder, anchors = s.paths(first)
    for damage in (None, folder/"outcome"/"journal"/"released", anchors/"outcome"):
        if damage:
            raw = damage.read_bytes()
            if damage.parent == anchors:
                damage.unlink()
            else:
                damage.write_bytes(raw + b" ")
            expected[first] = "Не проверено"
        before = stamp(root)
        fresh = d.Episodes(root)
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            inspect(fresh, expected)
            for name, states in truths.items():
                if damage and name == first:
                    try:
                        fresh.read(name)
                    except ValueError as exc:
                        print("rejected", str(exc))
                    else:
                        raise AssertionError("accepted damage")
                else:
                    accounts = fresh.read(name)[3]["single_case"]["values"]
                    assert tuple(accounts[r]["state"] for r in ("local","A")) == states
                    assert accounts["B"]["key"] is None
            future.assert_not_called()
        assert stamp(root) == before
        print(len(before[1]), "entries unchanged")
        if damage:
            damage.write_bytes(raw)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    with TemporaryDirectory() as tmp:
        run(Path(tmp)/"profile")


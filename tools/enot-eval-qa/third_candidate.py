"""Offline boundary and restart check, using only new temporary profiles."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import subprocess
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case


def stamp(root):
    return d.inventory(root), {p: p.stat().st_mtime_ns for p in root.rglob("*")}


def inspect(root, name, total, baseline):
    store = d.Episodes(root)
    if total < 150:
        _, result, before, report = store.read(name)
        assert result is None and report is None and c.C in before["row"]["rejected"]
        assert before["row"]["selection"]["selected"][c.C]["value"] == total
        assert d._episode_status(store, name)[0] == "plan"
    else:
        folder, receipts = store.paths(name)
        if baseline:
            assert not any(p.is_file() for f in (folder, receipts) for p in f.rglob("*"))
        for operation in (store.read, store.reveal):
            try:
                operation(name)
            except ValueError as exc:
                if baseline:
                    assert isinstance(exc, d.IncompleteSave)
                else:
                    assert isinstance(exc, d.SelectionRefused)
                    assert exc.turnovers == {c.A: 230, c.B: 287, c.C: total}
                    assert exc.selected == (c.A, c.B, c.C)
            else:
                raise AssertionError("unexpected plan")
        status, message = d._episode_status(store, name)
        assert status == ("failed" if baseline else "none"), message
        print(total, message)
        assert not (folder/"outcome").exists() and not (store.disclosures/name).exists()


def run(root, baseline):
    s = d.Episodes(root)
    control = s.new()
    control_pin = s.read(control)[0]
    pristine = [stamp(f) for f in s.paths(control)]
    trade, select = c.trade, c.volume_scan.select
    for total, index in ((98, 1), (149, 1), (150, 1), (151, 1), (150, 4)):
        def adjusted(seq, event, price, *args, **kw):
            if kw["symbol"] == c.C and seq == index:
                price += total - 98
            return trade(seq, event, price, *args, **kw)

        observations = []

        def capture(*args, **kw):
            result = select(*args, **kw)
            if c.C in result.get("measured", {}):
                observations.append((result["measured"][c.C]["value"], result["candidates"]))
            return result

        prior = set(s.names())
        with patch.object(c, "trade", adjusted), patch.object(c.volume_scan, "select", capture):
            try:
                name = s.new()
            except ValueError as exc:
                assert total >= 150
                if baseline:
                    assert str(exc) == "Fixture selection changed", exc
                else:
                    assert isinstance(exc, d.SelectionRefused), exc
                name, = set(s.names()) - prior
            else:
                assert total < 150
        expected = [c.A, c.B] + ([c.C] if total >= 150 else [])
        assert observations and all(item == (total, expected) for item in observations), observations
        print(total, index, expected, flush=True)
        before = stamp(root)
        subprocess.run([sys.executable, "-I", "-B", *sys.argv, "--read", str(root), name, str(total)],
                       check=True)
        assert stamp(root) == before
        assert d.Episodes(root).read(control)[0] == control_pin
        assert [stamp(f) for f in s.paths(control)] == pristine


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        if "--read" in sys.argv:
            inspect(Path(sys.argv[-3]), sys.argv[-2], int(sys.argv[-1]), "--baseline" in sys.argv)
        else:
            with TemporaryDirectory() as tmp:
                run(Path(tmp)/"profile", "--baseline" in sys.argv)
        future.assert_not_called()


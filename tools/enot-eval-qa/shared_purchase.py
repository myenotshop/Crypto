"""Offline. python -I -B shared_purchase.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


policy = c._policy
def single(role, candidates, values):
    a = policy(role, candidates, values)
    if role == "local":
        a[c.A] = c.decision("pass",c.D,60,"Снять первую заявку")
    return a


def exercise(root, path):
    s = d.Episodes(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        regular = s.new()
        with patch.object(c, "_policy", single):
            changed = s.new()
        plans = [s.read(n)[2] for n in (regular, changed)]
        future.assert_not_called()
    assert plans[0]["snapshot"] == plans[1]["snapshot"]
    left, right = (p["row"]["answers"] for p in plans)
    assert len(left) == len(right) == 6 and left[1:] == right[1:]
    assert left[0]["status"] == "idea" and right[0]["status"] == "pass"
    world = c._world(path)
    for same, name in enumerate((regular, changed)):
        folder = s.paths(name)[0]
        plan = d.inventory(folder/"plan")
        with patch.object(c, "_world", return_value=world):
            result = s.reveal(name)
        stage = folder/"outcome"
        assert json.loads((stage/"journal"/"trial"/"outcome.json").read_bytes())["future"] == world
        stamp = d.inventory(root)
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            _, seal, before, report = d.Episodes(root).read(name)
            future.assert_not_called()
        assert seal == result and before == plans[same]
        assert stamp == d.inventory(root) and plan == d.inventory(folder/"plan")
        summary = report["single_case"]
        a, b, no = [summary["values"][r] for r in c.ROLES]
        x, y = (6, -7) if path == "demo" else (-9, 10)
        if same:
            x = y
            assert a["ledger"] == b["ledger"] and a["valuation"] == b["valuation"]
        else:
            enter, skip, sale = a["ledger"]
            assert (enter["locked"], enter["after"], skip["reason"], sale["after"]) == (60, 40, "capital", 101+x)
        enter, sale = b["ledger"]
        assert (enter["key"], enter["locked"], enter["after"], sale["after"]) == ((c.SID, c.B), 70, 30, 101+y)
        assert (a["fees"], b["fees"], no["fees"]) == (2, 2, 0)
        assert (a["net"], b["net"], no["net"]) == (x, y, 0)
        assert [p["delta"] for p in summary["pairs"]] == [x-y, x, y]
        cards, notes, results = d.content(before, report)
        panel = d._pair_context(report, results, named=True)
        window = str((cards, notes, panel))
        shared = "Одна сделка на двух виртуальных счетах · одно наблюдение"
        assert (shared in window) == (same and not baseline)
        if same:
            assert "Снять первую заявку" in window and "Обе заявки по убыванию OI" in window
            assert ("В плане только один вход" in window) != baseline
        for ext in ("html","svg"):
            after = (stage/"screen"/("after."+ext)).read_text("utf8")
            blind = (stage/"screen"/("before."+ext)).read_text("utf8")
            assert shared not in blind
            assert (shared in after) == (same and not baseline)
            if same:
                assert ("Енот · выше OI" in after) == baseline
                assert "Енот · выбор по плану" in after
                for view in (after, blind):
                    assert ("Снять первую заявку" in view) != baseline
                if not baseline:
                    assert "TEST-B#1 · вход 70 · выход " + str(y+72) in after
        print(path, same, x, y, x-y, panel)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for path in ("demo", "reverse"):
            exercise(Path(tmp)/path, path)

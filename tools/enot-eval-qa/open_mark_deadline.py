"""Isolated UI01 controls. python -I -B open_mark_deadline.py tools/enot-eval [--baseline]."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv
limit = c.PLAN.grid.wait_ms
assert limit == 5000


def check(root, delay):
    store = d.Episodes(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        name = store.new()
        pin, _, before, _ = store.read(name)
        future.assert_not_called()
    folder = store.paths(name)[0]
    plan_stamp = d.inventory(folder/"plan")
    world = c._world("demo")
    rows = world["messages"][c.A]
    mark, = [r for r in rows if r["kind"] == "mark" and r["through_ms"] == c.D]
    if delay is None:
        rows.remove(mark)
    else:
        mark["received_ms"] = c.D + delay
    with patch.object(c, "_world", return_value=world) as provider:
        result = store.reveal(name, expected_pin=pin)
        provider.assert_called_once()
    assert d.inventory(folder/"plan") == plan_stamp
    saved = folder/"outcome"
    recorded = json.loads((saved/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]
    assert recorded == world["messages"]
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        pin2, result2, opened, report = d.Episodes(root).read(name)
        future.assert_not_called()
    assert (pin2, result2, opened) == (pin, result, before)
    assert d.inventory(root) == stamp
    values = report["single_case"]["values"]
    a = values["local"]
    assert [values[r]["net"] for r in c.ROLES] == [6, -7, 0]
    assert a["fees"] == 2
    enter, skip, sale = a["ledger"]
    assert enter["key"] == (c.SID, c.A) and skip["reason"] == "capital"
    assert (enter["before"], enter["after"], skip["after"], sale["after"]) == (101, 40, 40, 107)
    assert sale["at_ms"] == c.D + 60500
    first, *later = a["valuation"]["nodes"]
    assert first["cash"] == 40 and [r["equity"] for r in later] == [94, 92, 96, 103, 104, 107, 107]
    dd = a["valuation"]["drawdown"]
    valid = delay is not None and delay <= limit
    assert dd["lower"] == 9 and dd["upper"] == (9 if valid else None)
    if valid:
        price, = first["marks"]
        assert first["equity"] == 100 and price["value"] == 60 and price["proof_ms"] == c.D + delay
        phrase = f"Оценка счёта 100 · подтверждена +{delay} мс"
    else:
        assert first["equity"] is None and first["floor"] == 41 and not first["marks"]
        assert first["missing"] == [{"reason": "no_boundary", "key": (c.SID, c.A)}]
        phrase = ("Нет отметки на этот момент" if delay is None else f"Отметка пришла +{delay} мс")
    views = [str(d.content(opened, report)[2][0])]
    for ext in ("html", "svg"):
        orig = (folder/"plan"/"screen"/("before."+ext)).read_bytes()
        assert orig == (saved/"screen"/("before."+ext)).read_bytes()
        assert phrase not in orig.decode()
        views.append((saved/"screen"/("after."+ext)).read_text("utf8"))
    assert all((phrase in view) == (not baseline) for view in views)
    if not valid:
        assert "нет подтверждения полноты" in views[0]
        assert all(("нет подтверждения полноты" in v) == (not baseline) for v in views[1:])
        assert all("Разрыв " not in v for v in views)
    print(delay, first["equity"], first["missing"], dd, a["net"])
    return before["snapshot"], a["ledger"]


with TemporaryDirectory() as tmp:
    tests = [check(Path(tmp)/str(delay), delay) for delay in (500, 4999, 5000, 5001, None)]
    assert all(test == tests[0] for test in tests)


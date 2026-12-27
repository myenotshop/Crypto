"""Offline UI01. python -I -B exit_trade_age.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv
assert c.tape.AGE == 2000


def check(root, age):
    store = d.Episodes(root)
    name = store.new()
    pin, _, before, _ = store.read(name)
    folder = store.paths(name)[0]
    stamp = d.inventory(folder/"plan")
    world = c._world("demo")
    rows = world["messages"][c.A]
    tick = rows[-2]
    assert tick["kind"] == "trade" and tick["received_ms"] == c.Q and tick["price"] == 68
    if age is None:
        rows.remove(tick)
    else:
        tick["event_ms"] = c.Q - age
    with patch.object(c, "_world", return_value=world) as provider:
        result = store.reveal(name, expected_pin=pin)
        provider.assert_called_once()
    assert d.inventory(folder/"plan") == stamp
    stage = folder/"outcome"
    recorded = json.loads((stage/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]
    assert recorded == world["messages"]
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        pin2, result2, plan, report = d.Episodes(root).read(name)
        future.assert_not_called()
    assert (pin2, result2, plan) == (pin, result, before) and d.inventory(root) == stamp
    price, proof, why, known = c.tape._read(c.Q, c.Q+5000, tick["stream"], recorded[c.A])
    summary = report["single_case"]
    a = summary["values"]["local"]
    assert summary["values"]["A"]["net"] == -7 and summary["values"]["B"]["net"] == 0
    check_a, = [r for r in report["credit_checks"] if r["uid"] == c.A]
    assert check_a["permission_ms"] == c.Q+100 and check_a["price_ms"] == proof
    enter, skip, *sales = a["ledger"]
    assert (enter["locked"], enter["after"], skip["reason"]) == (60, 40, "capital")
    assert skip["key"] == (c.SID, c.B)
    valid = age is not None and age <= 2000
    if valid:
        assert (price, proof, why, known) == (68, c.Q+500, None, c.Q+500)
        assert (a["state"], a["fees"], a["net"]) == ("closed", 2, 6)
        sale, = sales
        assert (sale["action"], sale["at_ms"], sale["after"]) == ("exit", known, 107)
        assert sorted(p["delta"] for p in summary["pairs"]) == [-7, 6, 13]
        phrase = f"Возраст сделки {age} мс"
    else:
        assert (price, proof) == (None, None)
        assert (why, known) == (("gap", c.Q+5000) if age is None else ("stale", c.Q+500))
        assert not sales and check_a["earliest_credit_ms"] is None
        assert (a["state"], a["fees"], a["net"]) == ("missing_exit", 1, None)
        assert a["valuation"]["drawdown"] == {"lower": 9, "upper": None, "exact": None}
        assert [p["delta"] for p in summary["pairs"]] == [-7]
        phrase = "Нет сообщения о последней сделке" if age is None else "Сделка устарела"
    views = [str(d.content(plan, report)[2][0])]
    for ext in ("html", "svg"):
        saved = stage/"screen"
        raw = (saved/("before."+ext)).read_bytes()
        assert raw == (folder/"plan"/"screen"/("before."+ext)).read_bytes()
        assert phrase not in raw.decode()
        views.append((saved/("after."+ext)).read_text("utf8"))
    assert all((phrase in v) != baseline for v in views)
    if age in (1999, 2000):
        assert ("недостаточно для проверки всей минуты" in views[0]) == baseline
    print(age, why, known-c.D, a["state"], a["fees"], a["net"])
    return before["snapshot"], [v.replace(pin, "PIN").replace(result, "OUT")
                               .replace(pin[:12], "P").replace(result[:12], "O") for v in views]


with TemporaryDirectory() as tmp:
    tests = [check(Path(tmp)/str(age), age) for age in (1, 1999, 2000, 2001, None)]
    assert all(test[0] == tests[0][0] for test in tests)
    assert all((x == y) == baseline for x, y in zip(tests[-2][1], tests[-1][1]))


"""Offline. python -I -B grid_delivery.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def fixture(t):
    world = c._world("demo")
    rows = world["messages"][c.A]
    rows[2].update(price=39, received_ms=c.D+t)
    rows[4]["price"] = 81
    return world


def exercise(root, t):
    store = d.Episodes(root)
    name = store.new()
    folder, _ = store.paths(name)
    pin, _, before, _ = store.read(name)
    plan = d.inventory(folder/"plan")
    world = fixture(t)
    with patch.object(c, "_world", return_value=world) as provider:
        result = store.reveal(name, expected_pin=pin)
        provider.assert_called_once()
    assert plan == d.inventory(folder/"plan")
    stage = folder/"outcome"
    raw = (stage/"journal"/"trial"/"outcome.json").read_bytes()
    assert json.loads(raw)["future"] == world
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        pin2, result2, opened, report = d.Episodes(root).read(name)
        future.assert_not_called()
    assert (pin2, result2, opened) == (pin, result, before) and stamp == d.inventory(root)
    summary = report["single_case"]
    assert [summary["values"][r]["net"] for r in c.ROLES] == [6, -7, 0]
    account = summary["values"]["local"]
    entry, skip, sale = account["ledger"]
    assert (entry["at_ms"], entry["after"], skip["reason"], sale["after"], sale["at_ms"],
            account["fees"]) == (c.D, 40, "capital", 107, c.D+60500, 2)
    reservation = report["entry_round"]["variants"][0]["accounts"]["local"]["decisions"][0]
    assert (reservation["action"], reservation["amount"], reservation["free"]) == ("reserve", 61, 40)
    attempt, = [x for x in report["attempts"] if x["uid"] == c.A]
    assert (attempt["at_ms"], attempt["proof_ms"], attempt["status"]) == (c.D, c.D+100, "allowed")
    rows = world["messages"][c.A]
    stream = rows[0]["stream"]
    v = account["valuation"]
    late = t > 15000
    assert v["nodes"][1]["equity"] == (None if late else 79)
    assert v["nodes"][2]["equity"] == 121
    assert v["drawdown"]["lower"] == 25 and v["drawdown"]["upper"] == (None if late else 25)
    for tape in (rows, rows[::-1]):
        first = c.tape.read(c.D+10000, c.D+15000, stream, tape)
        assert first == ((None, None, "gap") if late else (39, c.D+10500, None)), first
        assert c.tape.read(c.D+10000, c.D+20500, stream, tape) == (39, c.D+max(10500,t), None)
        assert c.tape.read(c.D+20000, c.D+20500, stream, tape) == (81, c.D+20500, None)
    views = ["\n".join(d.content(opened, report)[2][0][2])]
    screen = stage/"screen"
    for ext in ("html", "svg"):
        views.append((screen/("after."+ext)).read_text(encoding="utf8"))
        blind = (screen/("before."+ext)).read_bytes()
        assert blind == (folder/"plan"/"screen"/("before."+ext)).read_bytes()
        assert "Первая цена выше цели · 81".encode() not in blind
    for view in views:
        lost = baseline and t >= 20000
        assert ("Данных недостаточно для проверки всей минуты" in view) == lost
        assert ("Точка +10000 мс · цена 39 не вошла в оценку" in view) == late
        assert ("Первая цена выше цели · 81" in view) != lost
        if not lost:
            assert "Порядок наблюдений · сначала ниже отмены, затем выше цели" in view
            assert "Цена 39" in view
        if not baseline and t >= 20000:
            assert ("№2 получена раньше №1" if t > 20000 else
                    "№1 и №2 получены в одну миллисекунду · порядок поступления неизвестен") in view
    print(t, account["net"], v["drawdown"], "lost" if lost else "both")
    return [summary["values"][r]["ledger"] for r in c.ROLES], summary["pairs"]


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        control = exercise(Path(tmp)/"control", 10000)
        for t in (19999, 20000, 20001):
            assert exercise(Path(tmp)/str(t), t) == control

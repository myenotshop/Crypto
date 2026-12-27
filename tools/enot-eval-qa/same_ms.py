"""Offline. python -I -B same_ms.py tools/enot-eval [--baseline]."""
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
    if t:
        for r in rows[4:]:
            r["seq" if r["kind"] == "trade" else "last_seq"] += 2
        rows[4:4] = [dict(rows[0], seq=2, event_ms=c.D+15000, received_ms=c.D+15001, price=t[0]),
                     dict(rows[0], seq=3, event_ms=c.D+15000, received_ms=c.D+15002, price=t[1]),
                     dict(rows[1], last_seq=3, through_ms=c.D+15001, received_ms=c.D+15003)]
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
    permissions = json.loads((stage/"journal"/"listings").read_bytes())
    rows = world["messages"][c.A]
    stream = rows[0]["stream"]
    v = account["valuation"]
    assert v["drawdown"]["exact"] == 9
    assert entry["locked"] == 60 and sale["after"]-sale["before"]+sale["fee"] == 68
    views = ["\n".join(d.content(opened, report)[2][0][2])]
    screen = stage/"screen"
    for ext in ("html", "svg"):
        views.append((screen/("after."+ext)).read_text(encoding="utf8"))
        blind = (screen/("before."+ext)).read_bytes()
        assert blind == (folder/"plan"/"screen"/("before."+ext)).read_bytes()
        assert "№2 перед №3".encode() not in blind
    if t:
        for tape in (rows, list(reversed(rows))):
            for cut in (15001, 15002, 15003):
                price, proof, gap = c.tape.read(c.D+15001, c.D+cut, stream, tape)
                if cut < 15003:
                    assert price is None and gap
                else:
                    assert (price, proof, gap) == (t[1], c.D+15003, None)
        witness = v["intrastep"]["witness"]["peak" if t[1] == 81 else "trough"]
        assert witness["equity"] == 40+t[1] and witness["at_ms"] == c.D+15001
        assert witness["proof_ms"] == c.D+15003 and witness["marks"][0]["seq"] == 3
        assert v["intrastep"]["lower"] == (29 if t[1] == 81 else 22)
        for view in views:
            assert ("Данных недостаточно для проверки всей минуты" in view) == baseline
            if not baseline:
                assert "№2 перед №3" in view
                assert f"Цена среза +15001 мс · №3 · {t[1]} · доказано +15003 мс" in view
                assert "Первая цена выше цели · 81" in view and "Цена 39" in view
                for i, value in enumerate(t, 2):
                    assert f"№{i} · цена {value} · событие +15000 мс · получено +{14999+i} мс" in view
    else:
        assert v["intrastep"]["lower"] == 9
    print(t, account["net"], v["intrastep"]["lower"])
    return [summary["values"][r]["ledger"] for r in c.ROLES], summary["pairs"]


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        control = exercise(Path(tmp)/"control", None)
        for t in ((81, 39), (39, 81)):
            assert exercise(Path(tmp)/str(t[0]), t) == control

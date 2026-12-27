"""Offline. python -I -B early_target.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def fixture(t, symbol=c.A):
    world = c._world("demo")
    rows = world["messages"][symbol]
    if t is not None:
        for r in rows[2:]:
            r["seq" if r["kind"] == "trade" else "last_seq"] += 1
        rows[2:2] = [dict(rows[0], seq=1, event_ms=c.D+98, received_ms=c.D+t, price=81),
                     dict(rows[1], last_seq=1, through_ms=c.D+t, received_ms=c.D+102)]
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
    node = v["nodes"][0]
    assert v["drawdown"]["exact"] == 9 and v["intrastep"]["lower"] == (29 if t else 9)
    assert entry["locked"] == 60 and sale["after"]-sale["before"]+sale["fee"] == 68
    views = ["\n".join(d.content(opened, report)[2][0][2])]
    screen = stage/"screen"
    for ext in ("html", "svg"):
        views.append((screen/("after."+ext)).read_text(encoding="utf8"))
        blind = (screen/("before."+ext)).read_bytes()
        assert blind == (folder/"plan"/"screen"/("before."+ext)).read_bytes()
        assert "цели · 81".encode() not in blind and "Вершина 121".encode() not in blind
    if t:
        for cut in (99, 100, 101, 102, 60099, 60100):
            facts = c.lr._read(c.PLAN, permissions, c.D+cut)[:2]
            buy = c.lr.entry.verdict(c.PLAN.initial, *facts, c.A, c.D)[0]
            close = c.lr.entry.verdict(c.PLAN.initial, *facts, c.A, c.D+t, closing=True)[0]
            assert (buy == "allowed") == (cut >= 100)
            assert (close == "allowed") == (cut >= 60100)
            assert (rows[2]["received_ms"] <= c.D+cut) == (cut >= t)
            if t <= cut <= 102:
                assert (c.tape.read(c.D+t, c.D+cut, stream, rows)[0] == 81) == (cut >= 102)
        peak = v["intrastep"]["witness"]["peak"]
        assert (peak["cash"], peak["equity"], peak["at_ms"], peak["proof_ms"]) == (40, 121, c.D+99, c.D+102)
        assert v["intrastep"]["witness"]["trough"]["equity"] == 92
        for view in views:
            assert "Первая цена выше цели · 81" in view
            assert f"Событие +98 мс · получено +{t} мс" in view
            assert ("Вершина 121 на +99 мс" in view) != baseline
            assert ("Цена выше цели" in view) != baseline
            if not baseline:
                assert "Оценка известна с +102 мс" in view
                assert "Сделка выше цели произошла до подтверждения входа" in view
                assert "продажа по уровню не задана" in view
                detail = {99:"получена до подтверждения входа", 100:"и допуск получены в одну миллисекунду",
                          101:"получена после подтверждения входа"}[t]
                assert "Цена выше цели "+detail in view
    print(t, account["net"], v["intrastep"]["lower"])
    return [summary["values"][r]["ledger"] for r in c.ROLES], summary["pairs"]


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        control = exercise(Path(tmp)/"control", None)
        for t in (99, 100, 101):
            assert exercise(Path(tmp)/str(t), t) == control

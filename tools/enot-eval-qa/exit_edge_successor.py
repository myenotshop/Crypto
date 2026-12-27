"""Offline. python -I -B exit_edge_successor.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def fixture(edge, symbol=c.A, got=60200):
    world = c._world("demo")
    if edge is not None:
        rows = world["messages"][symbol]
        rows[-1]["last_seq"] = 7 if edge < 60000 else 6
        rows.insert(-1, dict(rows[-2], seq=7, price=39, event_ms=c.D+edge, received_ms=c.D+got))
    return world


def exercise(root, edge):
    store = d.Episodes(root)
    name = store.new()
    folder, _ = store.paths(name)
    pin, _, before, _ = store.read(name)
    plan = d.inventory(folder/"plan")
    world = fixture(edge)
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
    earlier = edge == 59999
    successor = edge in (60000, 60001)
    price, proof = (39 if earlier else 68), (60200 if successor else 60500)
    net = price-60-2
    rows = world["messages"][c.A]
    stream = rows[0]["stream"]
    assert c.tape.read(c.Q, c.D+proof-1, stream, rows)[0] is None
    assert c.tape.read(c.Q, c.D+proof, stream, rows) == (price, c.D+proof, None)
    summary = report["single_case"]
    assert [summary["values"][r]["net"] for r in c.ROLES] == [net, -7, 0]
    assert [p["delta"] for p in summary["pairs"]] == [net+7, net, -7]
    account = summary["values"]["local"]
    entry, skip, sale = account["ledger"]
    assert (entry["after"], skip["reason"], sale["after"], sale["at_ms"], account["fees"]) == (
        40, "capital", 101+net, c.D+proof, 2)
    assert account["valuation"]["drawdown"]["exact"] == (26 if earlier else 9)
    lines = d.content(opened, report)[2][0][2]
    assert "Допуск выхода подтверждён +60100 мс" in lines
    assert f"Цена подтверждена +{proof} мс" in lines
    screen = stage/"screen"
    views = ["\n".join(lines)]
    for ext in ("html", "svg"):
        views.append((screen/("after."+ext)).read_text(encoding="utf8"))
        blind = (screen/("before."+ext)).read_text(encoding="utf8")
        assert "Все 6 цен выше уровня" not in blind and "Цена 39" not in blind
    for view in views:
        assert "Возраст сделки 1 мс" in view
        absent = baseline and edge is not None
        assert ("Данных недостаточно для проверки всей минуты" in view) == absent
        assert (view.count("Все 6 цен выше уровня") == (1 if view == views[0] else 2)) == (not earlier and not absent)
        assert ("Первая цена ниже уровня" in view) == (earlier and not absent)
        if earlier and not absent:
            assert "Цена 39" in view and "Событие +59999 мс · получено +60200 мс" in view
            assert "Порядок по номеру" in view and "Граница подтверждена отметкой +60500 мс" in view
        if successor and not absent:
            assert "Минимум наблюдений 52" in view and "Цена 39" not in view
            assert "Граница подтверждена сделкой №7 +60200 мс" in view
    print(edge, price, proof, net, lines[lines.index(c.A+" · уровень отмены 40")+1])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for edge in (None, 59999, 60000, 60001):
            exercise(Path(tmp)/str(edge), edge)

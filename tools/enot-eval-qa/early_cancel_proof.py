"""Offline. python -I -B early_cancel_proof.py tools/enot-eval [--baseline]."""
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
        rows[2:2] = [dict(rows[0], seq=1, event_ms=c.D+98, received_ms=c.D+99, price=39),
                     dict(rows[1], last_seq=1, through_ms=c.D+99, received_ms=c.D+t)]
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
    proof = 99 if t else 500
    assert node["equity"] == 100 and node["marks"][0]["proof_ms"] == c.D+proof
    assert c.tape.read(c.D, c.D+5000, stream, rows) == (60, c.D+proof, None)
    if t:
        for cut in (99, 100, 101):
            visible = [r for r in permissions if r["got_ms"] <= c.D+cut]
            assert bool(visible) == (cut >= 100)
            assert any(r.get("price") == 39 and r["received_ms"] <= c.D+cut for r in rows)
            price = c.tape.read(c.D+99, c.D+cut, stream, rows)[0]
            assert (price == 39) == (cut >= t)
            assert bool(visible and price == 39) == (cut >= max(100, t))
        dip = v["intrastep"]["witness"]["trough"]
        assert (dip["at_ms"], dip["equity"], dip["proof_ms"]) == (c.D+99, 79, c.D+t)
    assert v["drawdown"]["exact"] == 9 and v["intrastep"]["lower"] == (22 if t else 9)
    cards = d.content(opened, report)[2]
    screen = stage/"screen"
    views = ["\n".join(cards[0][2])]
    for ext in ("html", "svg"):
        views.append((screen/("after."+ext)).read_text(encoding="utf8"))
        blind = (screen/("before."+ext)).read_text(encoding="utf8")
        assert "Оценка счёта 100" not in blind and "Цена 39" not in blind
    for view in views:
        when = proof if baseline else max(100, proof)
        assert f"Оценка счёта 100 · подтверждена +{when} мс" in view
        if t:
            assert "Событие +98 мс · получено +99 мс" in view
            assert f"{c.A} · цена 39 · доказано +{t} мс" in view
            assert "Счёт 79 на +99 мс · оценка задним числом" in view
            if not baseline:
                assert f"Счёт 79 известен с +{max(100,t)} мс" in view
                assert "Оценка счёта 100 · подтверждена +99 мс" not in view
                assert "Цена ниже отмены получена до подтверждения входа" in view
                assert ("Цена и допуск в одну миллисекунду" in view) == (t == 100)
    print(t, proof, when, v["intrastep"]["lower"])
    return account["ledger"], summary["pairs"]


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        control = exercise(Path(tmp)/"control", None)
        for t in (99, 100, 101):
            assert exercise(Path(tmp)/str(t), t) == control

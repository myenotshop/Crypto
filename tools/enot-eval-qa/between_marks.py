"""Offline. python -I -B between_marks.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d
import equity_grid as grid

c = d.case
baseline = "--baseline" in sys.argv


def fixture(mark):
    world = c._world("demo")
    rows = world["messages"][c.A]
    if mark is not None:
        for row in rows[6:]:
            row["seq" if row["kind"] == "trade" else "last_seq"] += 1
        rows.insert(6, dict(rows[4], seq=3, event_ms=c.D+24999, received_ms=c.D+25000, price=39))
        if mark:
            rows.insert(7, dict(rows[5], last_seq=3, through_ms=c.D+25000, received_ms=c.D+25500))
    return world


def exercise(root, mark):
    store = d.Episodes(root)
    name = store.new()
    pin, _, before, _ = store.read(name)
    folder = store.paths(name)[0]
    stamp = d.inventory(folder/"plan")
    world = fixture(mark)
    with patch.object(c, "_world", return_value=world) as provider:
        result = store.reveal(name, expected_pin=pin)
        provider.assert_called_once()
    assert stamp == d.inventory(folder/"plan")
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
    assert (entry["after"], skip["reason"], sale["after"], sale["at_ms"], account["fees"]) == (
        40, "capital", 107, c.D+60500, 2)
    v = account["valuation"]
    assert [n["equity"] for n in v["nodes"]] == [100, 94, 92, 96, 103, 104, 107, 107]
    assert v["drawdown"]["exact"] == 9
    rows = world["messages"][c.A]
    h = c.D+25000
    value, proof, reason = c.tape.read(h, h+5000, rows[0]["stream"], rows)
    inside = v["intrastep"]
    if mark is None:
        assert reason == "stale" and inside["lower"] == 9
    else:
        assert (value, proof, reason) == (39, c.D+(25500 if mark else 30000), None)
        assert c.tape.read(h, proof-1, rows[0]["stream"], rows)[0] is None
        dip = inside["witness"]["trough"]
        assert (dip["equity"], dip["at_ms"], dip["proof_ms"], inside["lower"]) == (79, h, proof, 22)
    cards = d.content(opened, report)[2]
    lines = cards[0][2]
    bound = "Просадка с учётом движения между шагами ≥ 22"
    assert "Просадка 9 · шаг 10 с" in lines and (bound in lines) == (mark is not None)
    assert bound not in str(cards[1:])
    visible = mark is not None and (mark or not baseline)
    assert ("Цена 39" in lines) == visible
    for ext in ("html", "svg"):
        view = (stage/"screen"/("after."+ext)).read_text(encoding="utf8")
        blind = (stage/"screen"/("before."+ext)).read_text(encoding="utf8")
        assert bound not in blind and "Цена 39" not in blind
        assert ("Цена 39" in view) == visible
        assert (bound in view) == (not baseline and mark is not None)
        if mark is not None and not baseline:
            for line in ("Счёт 79 на +25000 мс · оценка задним числом",
                         f"{c.A} · цена 39 · доказано +{proof-c.D} мс",
                         "Событие +24999 мс · получено +25000 мс"):
                assert line in lines and line in view and line not in blind
    print(mark, inside["lower"], proof-c.D if proof else reason, visible)
    return account["ledger"], summary["pairs"]


def delays():
    for mark in (True, False):
        for lag in (0, 1, 500, 2000):
            rows = fixture(mark)["messages"][c.A]
            successor, = [r for r in rows if r.get("seq") == 4]
            successor["received_ms"] += lag
            spans = grid._price_spans(rows[0]["stream"], c.Q+5000, 5000, rows)
            actual = {h-c.D for a, b, n, _, _ in spans if n == 3 for h in range(a, b+1)}
            assert actual == set(range(25000+lag, 27000)) | ({25000} if mark else set())


if __name__ == "__main__":
    delays()
    with TemporaryDirectory() as tmp:
        a, b, other = [exercise(Path(tmp)/str(m), m) for m in (None, True, False)]
        assert a == b == other

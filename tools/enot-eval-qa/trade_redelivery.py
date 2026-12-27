"""Offline evidence. python -I -B trade_redelivery.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def exercise(root, delay):
    store = d.Episodes(root)
    name = store.new()
    pin, _, before, _ = store.read(name)
    folder = store.paths(name)[0]
    stamp = d.inventory(folder/"plan")
    world = c._world("even")
    rows = world["messages"][c.B]
    tick, = [r for r in rows if r["kind"] == "trade" and r["price"] < 50]
    assert (tick["seq"], tick["event_ms"], tick["received_ms"]) == (2, c.D+19999, c.D+20000)
    if delay is not None:
        rows.insert(rows.index(tick)+1, dict(tick, received_ms=tick["received_ms"]+delay))
    with patch.object(c, "_world", return_value=world) as provider:
        result = store.reveal(name, expected_pin=pin)
        provider.assert_called_once()
    assert d.inventory(folder/"plan") == stamp
    outcome = folder/"outcome"
    recorded = json.loads((outcome/"journal"/"trial"/"outcome.json").read_bytes())["future"]["messages"]
    assert recorded == world["messages"]
    trades = [r for r in recorded[c.B] if r["kind"] == "trade"]
    count = int(delay is not None)
    assert len(trades) == 7+count and len(rows) == 14+count
    assert len({(r["stream"], r["seq"], r["price"], r["event_ms"]) for r in trades}) == 7
    assert min(r["price"] for r in trades) == 30
    assert min(r["received_ms"] for r in trades if r["seq"] == 2) == c.D+20000
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        pin2, result2, opened, report = d.Episodes(root).read(name)
        future.assert_not_called()
    assert (pin2, result2, opened) == (pin, result, before) and d.inventory(root) == stamp
    summary = report["single_case"]
    account = summary["values"]["A"]
    assert [summary["values"][r]["net"] for r in c.ROLES] == [6, 0, 0]
    enter, sale = account["ledger"]
    assert enter["key"] == sale["key"] == (c.SID, c.B)
    assert (enter["after"], sale["after"], sale["at_ms"], account["fees"]) == (30, 101, c.D+60500, 2)
    assert account["state"] == "closed" and account["valuation"]["drawdown"]["exact"] == 41
    cards = d.content(opened, report)[2]
    lines = cards[1][2]
    present = not baseline or not count
    timing = "Событие +19999 мс · получено +20000 мс"
    for line in ("Первая цена ниже уровня", "Цена 30", timing, f"{c.B} · цель 90"):
        assert lines.count(line) == int(present), lines
    assert ("Данных недостаточно для проверки всей минуты." in lines) != present
    if not baseline:
        assert f"Уникальных сделок 7 · повторных доставок {count} · после решения 6" in lines
    for ext in ("html", "svg"):
        screen = outcome/"screen"
        raw = (screen/("before."+ext)).read_bytes()
        assert raw == (folder/"plan"/"screen"/("before."+ext)).read_bytes()
        assert timing not in raw.decode()
        after = (screen/("after."+ext)).read_text("utf8")
        assert ("Первая цена ниже уровня" in after) != baseline
        if not baseline:
            assert timing in after and f"повторных доставок {count}" in after
    print(delay, len(rows), len(trades), present, account["fees"], account["net"])
    return summary, report["credit_checks"], report["status"], cards[0], cards[2]


with TemporaryDirectory() as tmp:
    cases = [exercise(Path(tmp)/str(delay), delay) for delay in (None, 0, 1, 250, 499)]
    assert all(case == cases[0] for case in cases)


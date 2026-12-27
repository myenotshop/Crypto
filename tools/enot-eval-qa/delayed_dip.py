"""Offline. python -I -B delayed_dip.py tools/enot-eval [--baseline]."""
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


def exercise(root, receipt):
    s = d.Episodes(root)
    n = s.new()
    pin, _, plan, _ = s.read(n)
    folder = s.paths(n)[0]
    stamp = d.inventory(folder/"plan")
    w = c._world("even")
    rows = w["messages"][c.B]
    tick = rows[4]
    assert (tick["seq"], tick["event_ms"], tick["price"]) == (2, c.D+19999, 30)
    if receipt is None:
        rows.remove(tick)
    else:
        tick["received_ms"] = c.D + receipt
    with patch.object(c, "_world", return_value=w) as provider:
        result = s.reveal(n, expected_pin=pin)
        provider.assert_called_once()
    stage = folder/"outcome"
    assert stamp == d.inventory(folder/"plan")
    assert json.loads((stage/"journal"/"trial"/"outcome.json").read_bytes())["future"] == w
    old = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as provider:
        pin2, result2, opened, report = d.Episodes(root).read(n)
        provider.assert_not_called()
    assert old == d.inventory(root) and (pin2, result2, opened) == (pin, result, plan)
    summary = report["single_case"]
    values = summary["values"]
    assert [values[r]["net"] for r in c.ROLES] == [6, 0, 0]
    a = values["A"]
    buy, sale = a["ledger"]
    assert (buy["after"], sale["after"], sale["at_ms"], a["fees"]) == (30, 101, c.D+60500, 2)
    v = a["valuation"]
    node = v["nodes"][2]
    timely = receipt is not None and receipt <= 25000
    stream = rows[0]["stream"]
    h = c.D+20000
    assert node["at_ms"] == h and node["cash"] == 30
    quote = c.tape.read(h, h+5000, stream, rows)
    if timely:
        proof = max(20500, receipt)
        assert quote == (30, c.D+proof, None)
        assert node["equity"] == 60 and node["marks"][0]["proof_ms"] == c.D+proof
        assert v["drawdown"]["exact"] == 41
    else:
        assert node["equity"] is None and node["missing"][0]["reason"] == quote[2] == "gap"
        assert v["drawdown"]["exact"] is None
        assert c.tape.read(h, c.Q+5000, stream, rows)[0] == (30 if receipt else None)
    assert v["intrastep"]["lower"] == (41 if timely else 1)
    spans = grid._price_spans(stream, c.Q+5000, 5000, rows)
    assert {t for lo, hi, seq, _, _ in spans if seq == 2 for t in range(lo, hi+1)} == ({h} if timely else set())
    cards = d.content(opened, report)[2]
    lines = cards[1][2]
    views = [str(lines)]
    for ext in ("html", "svg"):
        before = (stage/"screen"/("before."+ext)).read_text(encoding="utf8")
        assert "Событие +19999 мс" not in before and "Счёт 60 на +20000" not in before
        views.append((stage/"screen"/("after."+ext)).read_text(encoding="utf8"))
    for text in views:
        assert ("Цена 30" in text) == (
            receipt == 20000 if baseline else receipt is not None)
        if not baseline:
            if receipt is not None:
                assert f"Событие +19999 мс · получено +{receipt} мс" in text and "Цена 30" in text
            if timely:
                assert f"Счёт 60 на +20000 мс · доказано +{proof} мс" in text
            else:
                assert "Счёт 60 на +20000 мс" not in text
                assert ("Сделки №2 нет в записи" if receipt is None else
                        "Сделка №2 пришла +25001 мс · срок +25000 мс") in text
    print(receipt, node["equity"], v["drawdown"], quote, lines[3])
    return a["ledger"], summary["pairs"], values["local"], values["B"], lines


def boundary_checks():
    h = c.D + 20000
    for got, mark, expected in ((20000, 25000, None), (20000, 25001, "no_boundary"),
                                (25001, 20500, "gap"), (25001, 25001, "no_boundary")):
        rows = c._world("even")["messages"][c.B]
        rows[4]["received_ms"] = c.D + got
        rows[5]["received_ms"] = c.D + mark
        stream = rows[0]["stream"]
        assert c.tape.read(h, h+5000, stream, rows)[2] == expected
        assert c.tape.read(h, c.Q+5000, stream, rows) == (30, c.D+max(got, mark), None)
    for offset in (1, 1999, 2000):
        rows = c._world("even")["messages"][c.B]
        rows[4]["received_ms"] = h+5001
        rows.append(dict(rows[5], through_ms=h+offset, received_ms=h+5001))
        spans = grid._price_spans(rows[0]["stream"], c.Q+5000, 5000, rows)
        assert [(a-h, b-h) for a, b, n, _, _ in spans if n == 2] == [(1, min(offset, 1999))]


if __name__ == "__main__":
    boundary_checks()
    with TemporaryDirectory() as tmp:
        data = [exercise(Path(tmp)/str(t), t) for t in (20000, 24999, 25000, 25001, None)]
        assert all(x[:-1] == data[0][:-1] for x in data)
        assert (data[-1][-1] == data[-2][-1]) == baseline
        assert (data[1][-1] == data[2][-1]) == baseline

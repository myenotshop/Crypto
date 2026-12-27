"""Offline. python -I -B reserve_dip.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def prepare(s, mode, low):
    initial = c.prepare
    with patch.object(c, "prepare", lambda path: initial(path, mode)):
        n = s.new()
    pin = s.read(n)[0]
    w = c._world("even")
    tick, = [r for r in w["messages"][c.B] if r.get("seq") == 2]
    assert (tick["price"], tick["event_ms"], tick["received_ms"]) == (30, c.D+19999, c.D+20000)
    tick["price"] = low
    with patch.object(c, "_world", return_value=w) as provider:
        result = s.reveal(n, expected_pin=pin)
        provider.assert_called_once()
    return n, pin, result, w


def exercise(root, mode, low):
    s = d.Episodes(root)
    n, pin, result, world = prepare(s, mode, low)
    stage = s.paths(n)[0]/"outcome"
    raw = (stage/"journal"/"trial"/"outcome.json").read_bytes()
    assert json.loads(raw)["future"] == world
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        pin2, result2, opened, report = d.Episodes(root).read(n)
        future.assert_not_called()
    assert (pin, result) == (pin2, result2) and stamp == d.inventory(root)
    late = mode == "late-entry"
    summary = report["single_case"]
    values = summary["values"]
    cards = d.content(opened, report)[2]
    assert [v[-1] for v in cards] == ([0, 0, 0] if late else [6, 0, 0])
    assert [x["delta"] for x in summary["pairs"]] == ([0, 0, 0] if late else [6, 6, 0])
    batch, = report["entry_round"]["variants"]
    for i, role in enumerate(c.ROLES):
        v = values[role]
        reserve = batch["accounts"][role]
        buys_b = role == "A" or (late and role == "local")
        dd = (101-30-low) if buys_b else (9 if role == "local" else 0)
        assert v["valuation"]["drawdown"]["exact"] == dd
        assert ("Цена 30" in cards[i][2]) == (buys_b and low == 30)
        assert v["fees"] == (0 if role == "B" else 2)
        if buys_b:
            buy, sale = [r for r in v["ledger"] if r["action"] in ("enter", "exit")]
            assert buy["key"] == sale["key"] == (c.SID, c.B)
            assert (buy["after"], sale["after"], sale["at_ms"]) == (30, 101, c.Q+500)
            assert cards[i][1] == "0 · сделка"
        elif role == "B":
            assert cards[i][1] == "0 · без входа"
        if late and role == "local":
            assert not reserve["settled"]["ledger"] and reserve["settled"]["fees"] == 0
            assert reserve["settled"]["cash"] == 101
            assert reserve["valuation"]["drawdown"]["exact"] == 0
            first, second = reserve["decisions"]
            assert (first["amount"], first["free"], second["action"]) == (61, 40, "skip")
            assert reserve["released"][0]["at_ms"] == c.D+100
        else:
            assert reserve["valuation"]["drawdown"]["exact"] == dd
    for ext in ("html", "svg"):
        screen = stage/"screen"
        view = (screen/("after."+ext)).read_text(encoding="utf8")
        blind = (screen/("before."+ext)).read_text(encoding="utf8")
        assert "Енот задним числом" not in blind and "покупок не было" not in blind
        assert ("Енот с резервом" in view) == late
        assert ("покупок не было" in view) == (late and not baseline)
        assert ("Енот задним числом" in view) == (late and not baseline)
        if late:
            actor = "Енот · выше OI" if baseline else "Енот задним числом"
            assert actor == cards[0][0]
            assert f"{actor} · До затрат +2 · комиссии 2 · чистыми 0" in view
            assert f"{actor} − Лидер оборота = +0" in view
            assert (f"{actor} · Цена 30" in view) == (low == 30)
            assert "Остаток 101 · комиссии 0 · Просадка 0" in view
            if not baseline:
                assert "без варианта с резервом" in view
                assert "Енот · выше OI · Цена 30" not in view
    print(mode, low, [values[k]["valuation"]["drawdown"]["exact"] for k in c.ROLES])
    return [values[k]["ledger"] for k in c.ROLES], summary["pairs"], batch["accounts"]["local"]


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        a = exercise(Path(tmp)/"dip", "late-entry", 30)
        b = exercise(Path(tmp)/"flat", "late-entry", 70)
        assert a == b
        exercise(Path(tmp)/"normal", "normal", 30)

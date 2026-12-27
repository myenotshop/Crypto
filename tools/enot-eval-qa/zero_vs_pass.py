"""Replay the zero-net trade, no entry and an unpriced exit without network or live data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d


def run(root, world, baseline):
    s = d.Episodes(root)
    name = s.new()
    c = d.case
    feed = c._world(world)
    last = [r["price"] for r in feed["messages"][c.B]
            if r["kind"] == "trade" and r["received_ms"] == c.D + 60000]
    priced = world == "even"
    assert last == ([72] if priced else [])
    with patch.object(c, "_world", return_value=feed):
        s.reveal(name)
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        _, _, before, report = d.Episodes(root).read(name)
        future.assert_not_called()
    assert d.inventory(root) == stamp
    accounts = report["single_case"]["values"]
    leader, refusal = accounts["A"], accounts["B"]
    assert refusal["state"] == "pass" and refusal["fees"] == refusal["net"] == 0
    assert not any(x["action"] in ("enter", "exit") for x in refusal["ledger"])
    entry, *rest = leader["ledger"]
    assert entry["key"] == (c.SID, c.B) and entry["action"] == "enter"
    assert entry["before"] == 101 and entry["after"] == 30 and entry["fee"] == 1
    assert entry["locked"] == 70
    delta = [p["delta"] for p in report["single_case"]["pairs"]
             if (p["left"], p["right"]) == ("A", "B")]
    if priced:
        sale, = rest
        assert sale["action"] == "exit" and sale["after"] == 101 and sale["fee"] == 1 and sale["at_ms"] == c.D + 60500
        assert leader["state"] == "closed" and leader["fees"] == 2
        assert last[0] - entry["locked"] - leader["fees"] == leader["net"] == 0
        assert delta == [0]
    else:
        assert not rest and leader["state"] == "missing_exit"
        assert leader["net"] is None and leader["fees"] == 1 and not delta
    rows = d.content(before, report)[2]
    folder = s.paths(name)[0]/"outcome"/"screen"
    copies = [(folder/("after."+ext)).read_text(encoding="utf8") for ext in ("html","svg")]
    for output in (str(rows), *copies):
        assert ("Итог неизвестен" in output) == (not priced)
        if baseline:
            assert output.count("0 чистыми") == (2 if priced else 1)
        else:
            assert "0 · без входа" in output
            assert ("0 · сделка" in output) == priced
            assert ("До затрат +2 · комиссии 2 · чистыми 0" in output) == priced
    if priced and baseline:
        assert ["До затрат +2" in output for output in (str(rows), *copies)] == [False, True, False]
    print(world, rows[1][1], rows[2][1], leader["fees"], delta)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    for world in ("even", "gap-b"):
        with TemporaryDirectory() as tmp:
            run(Path(tmp)/"profile", world, "--baseline" in sys.argv)


"""Verify visible M1 arithmetic against the minute journal, offline."""
from copy import deepcopy
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d


class Visible(HTMLParser):
    hidden = False
    def handle_starttag(self, tag, attrs):
        if tag in ("style", "title"):
            self.hidden = True

    def handle_endtag(self, tag):
        if tag in ("style", "title"):
            self.hidden = False

    def handle_data(self, data):
        if not self.hidden:
            self.lines.append(data)


def visible(html):
    reader = Visible()
    reader.lines = []
    reader.feed(html)
    reader.close()
    return reader.lines


def draw(args, name):
    w = d.Window.__new__(d.Window)
    w.tk, w.canvas, w.label, w.body = Mock(), Mock(), Mock(), Mock()
    with patch("tkinter.font.Font") as font:
        font.return_value.metrics.return_value = 18
        font.return_value.measure.return_value = 30
        w.draw(*args, name=name)
    graph = w.tk.Canvas.return_value
    for call in graph.bind.call_args_list:
        call.args[1](SimpleNamespace(width=210))
    return ([call.args[1] for call in w.label.call_args_list] +
            [call.kwargs["text"] for call in graph.create_text.call_args_list])


def check(home, baseline):
    c = d.case
    store = d.Episodes(home)
    with patch.object(c, "_world", side_effect=AssertionError):
        name = store.new()
        stamp = d.inventory(home)
        args = d.Episodes(home).read(name)
        assert args[1] is args[3] is None
        root = store.paths(name)[0] / "plan"
        html = (root / "screen" / "before.html").read_bytes()
        print(sha256(html).hexdigest())
        lines = visible(html.decode())
        window = draw(args, name)
        before = args[2]
        rows = json.loads((root / "journal" / "minute").read_bytes())["messages"]
        evidence = before["row"]["selection"]["selected"]
        for symbol in c.PLAN.initial:
            trades = sorted((m for m in rows if m["symbol"] == symbol and m["kind"] == "trade"),
                            key=lambda m: m["seq"])
            count, = [m["count"] for m in rows if m["symbol"] == symbol and m["kind"] == "count"]
            assert len(trades) == count == 4
            amount = sum(m["price"] * m["qty"] for m in trades)
            assert amount == evidence[symbol]["value"]
            assert (symbol in before["row"]["rejected"]) == (amount < c.M.rule.reject_below)
            formula = " + ".join(f'{m["price"]} × {m["qty"]}' for m in trades) + f" = {amount}"
            for output in (lines, window):
                assert all(str(m["price"]) in output for m in trades)
                assert any(symbol in s and f"оборот {amount}" in s for s in output)
                assert output.count(formula) == int(not baseline)
                assert output.count("Сделок M1 · 4 из 4 · цена × количество") == (0 if baseline else 3)
                if baseline:
                    assert not any(re.search(r"\d × \d", s) for s in output)
            print(symbol, formula)
        for symbol, seq, qty, expected in ((c.A, 2, 2, 288), (c.C, 4, 4, 170)):
            changed = deepcopy(rows)
            for m in changed:
                if m["symbol"] == symbol and m["kind"] == "trade" and m["seq"] == seq:
                    m["qty"] = qty
            measured = c.volume_scan.select(c.M.rule, c.SID, c.M.at_ms, c.PLAN.initial, changed)
            assert measured["measured"][symbol]["value"] == expected
            assert symbol in measured["candidates"]
            if symbol == c.A:
                assert expected > evidence[c.B]["value"]
            try:
                c.chart.series(c.M.rule, c.M.at_ms, evidence, changed)
            except ValueError as exc:
                assert str(exc) == "Chart does not match minute evidence"
            else:
                raise AssertionError("stale evidence")
            print(symbol, expected, "stale evidence rejected")
        assert stamp == d.inventory(home)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    with TemporaryDirectory() as temp:
        check(Path(temp)/"home", "--baseline" in sys.argv)


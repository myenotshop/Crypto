"""Offline. python -I -B late_stop.py tools/enot-eval [--baseline]."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as desktop

c = desktop.case
baseline = "--baseline" in sys.argv


def run(home, t):
    store = desktop.Episodes(home)
    encode, prepare = c.as_bytes, c.prepare

    def move(rows):
        if isinstance(rows, list) and any(isinstance(r, dict) and r.get("kind") == "stop_exit" for r in rows):
            rows = sorted([dict(r, got_ms=c.D+t) if r["kind"] == "stop_exit" else r
                           for r in rows], key=lambda r: r["got_ms"])
        return encode(rows)

    with patch.object(c, "prepare", lambda root: prepare(root, "held-b")), patch.object(
            c, "as_bytes", move), patch.object(c, "_world", side_effect=AssertionError):
        try:
            name = store.new()
        except ValueError as exc:
            assert t == 61001 and (str(exc) == "Outside registered capture" if baseline
                                   else isinstance(exc, desktop.LateListing))
            name, = store.names()
    folder, anchors = store.paths(name)
    stage = folder/"plan"
    feed = json.loads((stage/"journal"/"listings").read_bytes())
    event, = [r for r in feed if r["kind"] == "stop_exit"]
    assert event["got_ms"] == c.D+t and event["effective_ms"] == c.D+30000 and event["uid"] == c.B
    for cut in ({61000, min(t-1, 61000)} if t > 60100 else {61000}):
        ev, marks, _ = c.lr._read(c.PLAN, feed, c.D+cut)
        verdicts = [c.lr.entry.verdict(c.PLAN.initial, ev, marks, u, c.Q, closing=True)
                    for u in (c.A, c.B)]
        assert verdicts == ([("unproven", "gap")]*2 if cut < t else
                            [("allowed", "open"), ("denied", "stopped")])
    if t == 61001:
        assert not any(p.exists() for p in (stage/"journal"/"frozen", stage/"screen", folder/"outcome"))
        state, message = desktop._episode_status(store, name)
        print(t, state, message)
        assert state == ("failed" if baseline else "none")
        if not baseline:
            assert "+61001" in message and "+61000" in message
    else:
        pin = store.read(name)[0]
        stamp = desktop.inventory(stage)
        result = store.reveal(name)
        assert desktop.inventory(stage) == stamp
        with patch.object(c, "_world", side_effect=AssertionError):
            p, q, _, report = desktop.Episodes(home).read(name)
        assert (p, q) == (pin, result)
        local, leader, abstain = [report["single_case"]["values"][r] for r in c.ROLES]
        assert [r["action"] for r in local["ledger"]] == ["enter", "skip", "exit"]
        sale = local["ledger"][-1]
        assert (sale["before"], sale["after"], local["fees"], local["net"]) == (40, 107, 2, 6)
        assert len(leader["ledger"]) == 1 and leader["ledger"][0]["after"] == 30
        assert leader["fees"] == 1 and leader["net"] is None and not abstain["ledger"]
        a, = [r for r in report["credit_checks"] if r["uid"] == c.A]
        assert a["price_ms"] == c.D+60500 and a["permission_ms"] == c.D+max(t, 60100)
        assert a["earliest_credit_ms"] == sale["at_ms"] == c.D+max(t, 60500)
        notes = report["position_notes"]
        assert f"Итог запрета подтверждён +{max(t,60100)} мс" in notes["A"]
        marker = "Общая лента допуска"
        assert (marker in str(notes["local"])) == (not baseline and t > 60100)
        for ext in ("html", "svg"):
            page = (folder/"outcome"/"screen"/("after."+ext)).read_text(encoding="utf8")
            assert (marker in page) == (not baseline and t > 60100)
            assert ("Ждали подтверждения допуска" in page) == (not baseline and t > 60500)
            assert marker not in (stage/"screen"/("before."+ext)).read_text(encoding="utf8")
        print(t, a["permission_ms"]-c.D, sale["at_ms"]-c.D, sale["after"])
    stamp = desktop.inventory(home)
    with patch.object(c, "_world", side_effect=AssertionError):
        assert desktop._episode_status(store, name)[0] == ("open" if t <= 61000 else state)
        try:
            store.reveal(name)
        except ValueError:
            pass
        else:
            raise AssertionError("Unexpected reveal")
    assert desktop.inventory(home) == stamp


def check_redelivery():
    """A duplicate of a resumption cannot supply the missing stop."""
    original, prepare = c.as_bytes, c.prepare


    def move(rows):
        if isinstance(rows,list) and any(isinstance(x,dict) and x.get('kind')=='stop_exit' for x in rows):
            first,stop,last = rows
            second = dict(stop, kind="go_exit", seq=2, effective_ms=c.D+45000, got_ms=c.D+50100)
            rows=[first,second,dict(last,last=2),dict(second,got_ms=c.D+60700),dict(stop,got_ms=c.D+60998)]
        return original(rows)

    with TemporaryDirectory() as tmp:
        s=desktop.Episodes(Path(tmp)/'p')
        with patch.object(c,'prepare',lambda root:prepare(root,'held-b')),patch.object(c,'as_bytes',move):
            n=s.new()
        s.reveal(n)
        stamp=desktop.inventory(s.home)
        with patch.object(c,'_world',side_effect=AssertionError):
            rep=s.read(n)[3]
            for role in ('local','A'):
                lines=rep['position_notes'][role]
                print(role, "duplicate #2, waiting for #1", lines[1])
                assert ("Не хватало сообщения №1 · TEST-B#1 · получено +60998 мс" in lines) == (not baseline)
                assert rep["single_case"]["values"][role]["ledger"][-1]["at_ms"]==c.D+60998
        assert desktop.inventory(s.home)==stamp


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for t in (30100, 60999, 61000, 61001):
            run(Path(tmp)/str(t), t)
    check_redelivery()

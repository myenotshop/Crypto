"""Synthetic M1. Run python -I -B turnover_leader.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def check(root, total):
    trade = c.trade
    store = d.Episodes(root)
    policies = []

    def adjusted(seq, event, price, *args, **kw):
        if kw["symbol"] == c.A and seq == 1:
            price += total - 230
        return trade(seq, event, price, *args, **kw)

    def record(role, candidates, values):
        answers = policy(role, candidates, values)
        if role == "A":
            policies.append((answers, values.copy()))
        return answers

    policy = c._policy
    with patch.object(c, "trade", adjusted), patch.object(c, "_policy", record), \
            patch.object(c, "_world", side_effect=AssertionError) as future:
        try:
            name = store.new()
        except ValueError as exc:
            assert total == 287
            if baseline:
                assert str(exc) == "No unique M1 leader", exc
                name, = store.names()
                assert policies[0][1] == {c.A: 287, c.B: 287}
                answers, values = policies[0]
                assert answers[c.A]["action"] == "idea" and answers[c.B]["action"] == "pass"
                reversed_pair = [dict(symbol=s, inputs={"price": {"value": p}})
                                 for s, p in ((c.B, 70), (c.A, 60))]
                reverse = policy("A", reversed_pair, dict(reversed(list(values.items()))))
                assert reverse[c.B]["action"] == "idea" and reverse[c.A]["action"] == "pass"
            else:
                assert isinstance(exc, d.SelectionRefused) and exc.tied
                name = exc.name
                assert not policies
        else:
            assert total != 287
        future.assert_not_called()
    folder, anchors = store.paths(name)
    journal = folder/"plan"/"journal"
    minute = json.loads((journal/"minute").read_bytes())
    assert [minute["measured"][s]["value"] for s in (c.A, c.B, c.C)] == [total, 287, 98]
    names, _ = c.lr.before(c.PLAN, c.lr.pin(c.PLAN), c.SID, [])
    selection = c.volume_scan.select(c.M.rule, c.SID, c.M.at_ms, names, minute["messages"])
    assert selection["candidates"] == [c.A, c.B]
    if total == 287:
        assert (journal/"frozen").exists() == baseline and not (folder/"plan"/"screen").exists()
        assert bool(list(anchors.iterdir())) != baseline
        fresh = d.Episodes(root)
        stamp = d.inventory(root)
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            for op in (fresh.read, fresh.reveal):
                try:
                    op(name)
                except ValueError as exc:
                    assert isinstance(exc, d.IncompleteSave if baseline else d.SelectionRefused)
                else:
                    raise AssertionError("unverified tie accepted")
            kind, message = d._episode_status(fresh, name)
            assert kind == ("failed" if baseline else "none")
            if not baseline:
                assert "287" in message and "без входа" in message
            future.assert_not_called()
        assert d.inventory(root) == stamp and not (store.disclosures/name).exists()
        print(total, message)
        return

    leader = c.A if total > 287 else c.B
    label = "оборот выше у " + ("B" if baseline or leader == c.B else "A")
    for revealed in (False, True):
        stamp = d.inventory(root)
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            pin, _, before, report = d.Episodes(root).read(name)
            plans = before["row"]["answers"]
            assert [a["symbol"] for a in plans if a["actor"] == "A" and a["status"] == "idea"] == [leader]
            assert [(x["inputs"]["price"]["value"], x["inputs"]["oi"]["value"])
                    for x in before["snapshot"]["candidates"]] == [(60, 900), (70, 700)]
            note = d.content(before, report)[1][0]
            assert label in note, note
            future.assert_not_called()
        assert stamp == d.inventory(root)
        if not revealed:
            assert report is None
            store.reveal(name, expected_pin=pin)
    values = report["single_case"]["values"]
    a = values["A"]
    enter, exit_row = a["ledger"]
    assert a["key"] == (c.SID, leader) and enter["key"] == exit_row["key"] == a["key"]
    assert (enter["fee"], exit_row["fee"]) == (1, 1)
    assert (enter["locked"], exit_row["after"] - exit_row["before"] + 1,
            a["net"]) == ((60, 68, 6) if leader == c.A else (70, 65, -7))
    assert values["local"]["net"] == 6 and values["B"]["net"] == 0
    print(total, leader, a["net"], note)


for value in (230, 286, 287, 288):
    with TemporaryDirectory() as tmp:
        check(Path(tmp)/"profile", value)


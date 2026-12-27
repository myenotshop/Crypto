"""Offline UI01 experiment. python -I -B oi_order.py tools/enot-eval [--baseline]."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import capital
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def isolated_replay(snapshot, score):
    # Separate ledger only. Never release a rejected episode.
    for swap in ([False, True] if score == 700 else [False]):
        for reverse in (False, True):
            snap = deepcopy(snapshot)
            a, b = snap["candidates"]
            if swap:
                a["symbol"], b["symbol"] = b["symbol"], a["symbol"]
            if reverse:
                snap["candidates"].reverse()
            batch = capital.Batch(snap, c.D, 2000, 15000, 1)
            sales = [capital.Exit((c.SID, item["symbol"]), c.Q, price, 1)
                     for item, price in ((a, 68), (b, 65))]
            sim = capital.replay(101, [batch], sales, release_first=False)
            enter, skip, exit_row = sim["ledger"]
            cheap = score > 700 or (score == 700 and not swap)
            assert enter["key"] == (c.SID, c.A if score >= 700 else c.B)
            assert enter["action"] == "enter" and exit_row["action"] == "exit"
            assert skip["action"] == "skip" and skip["reason"] == "capital"
            assert (enter["after"], sim["cash"], sim["net"]) == (
                (40, 107, 6) if cheap else (30, 94, -7))
            assert sim["fees"] == 2


def exercise(home, score):
    store = d.Episodes(home)
    obs = c.fx.obs
    replacements = []

    def adjust(value, at, *args, **kw):
        if value == 900 and at == c.T + 100:
            replacements.append(value)
            value = score
        return obs(value, at, *args, **kw)

    with patch.object(c.fx, "obs", adjust), patch.object(c, "_world", side_effect=AssertionError) as future:
        try:
            name = store.new()
        except ValueError as exc:
            assert score <= 700
            if baseline:
                assert str(exc) == "Fixture priority changed", exc
            else:
                assert isinstance(exc, d.PriorityRefused) and exc.scores == (score, 700)
            name, = store.names()
        else:
            assert score > 700
        assert replacements == [900]
        future.assert_not_called()
    folder, anchors = store.paths(name)
    journal = folder/"plan"/"journal"
    stamp = d.inventory(home)
    pin = d.digest((journal/"frozen").read_bytes())
    before, report = c.view(journal, pin)
    snap = before["snapshot"]
    assert report is None
    assert [(x["inputs"]["price"]["value"], x["inputs"]["oi"]["value"])
            for x in snap["candidates"]] == [(60, score), (70, 700)]
    assert [(x["symbol"], x["entry"]) for x in before["row"]["answers"]
            if x["actor"] == "local"] == [(c.A, "now"), (c.B, "now")]
    isolated_replay(snap, score)
    fresh = d.Episodes(home)
    if score <= 700:
        assert not (folder/"plan"/"screen").exists()
        assert bool(list(anchors.iterdir())) != baseline
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            for op in (fresh.read, fresh.reveal):
                try:
                    op(name)
                except ValueError as exc:
                    assert isinstance(exc, d.IncompleteSave if baseline else d.PriorityRefused)
                else:
                    raise AssertionError("refused plan opened")
            kind, reason = d._episode_status(fresh, name)
            assert kind == ("failed" if baseline else "none")
            if not baseline:
                assert str(score) in reason and "без входа" in reason
            future.assert_not_called()
        assert not (store.disclosures/name).exists() and d.inventory(home) == stamp
        print(score, reason)
    else:
        assert fresh.read(name)[:2] == (pin, None)
        note = d.content(before, None)[1][1]
        assert "останется 40" in note and "71" in note
        if not baseline:
            assert "Сначала A" in note and str(score) in note
            for ext in ("html", "svg"):
                assert note in (folder/"plan"/"screen"/("before."+ext)).read_text("utf-8")
        assert d.inventory(home) == stamp
        fresh.reveal(name, expected_pin=pin)
        stamp = d.inventory(home)
        with patch.object(c, "_world", side_effect=AssertionError) as future:
            pin2, _, saved, report = d.Episodes(home).read(name)
            assert pin2 == pin and saved["snapshot"] == snap
            account = report["single_case"]["values"]["local"]
            enter, skip, sale = account["ledger"]
            assert [r["action"] for r in account["ledger"]] == ["enter", "skip", "exit"]
            assert enter["key"] == sale["key"] == (c.SID, c.A)
            assert skip["key"] == (c.SID, c.B) and skip["reason"] == "capital"
            assert (enter["after"], skip["after"], sale["after"], account["net"]) == (40, 40, 107, 6)
            assert enter["fee"] == sale["fee"] == 1 and skip["fee"] == 0
            future.assert_not_called()
        assert d.inventory(home) == stamp
        print(score, note, account["net"])
    snap["candidates"][0]["inputs"]["oi"]["value"] = 900
    return snap


with TemporaryDirectory() as tmp:
    snapshots = [exercise(Path(tmp)/str(value), value) for value in (900, 701, 700, 699)]
    assert all(s == snapshots[0] for s in snapshots)


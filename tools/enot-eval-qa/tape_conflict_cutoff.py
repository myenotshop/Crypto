"""Offline. python -I -B tape_conflict_cutoff.py tools/enot-eval [--baseline]."""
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
    folder, anchors = store.paths(name)
    plan = d.inventory(folder/"plan")
    world = c._world("demo")
    rows = world["messages"][c.A]
    tick = rows[-2]
    assert (tick["seq"], tick["event_ms"], tick["received_ms"], tick["price"]) == (6, c.Q-1, c.Q, 68)
    if delay is not None:
        rows.append(dict(tick, price=69, received_ms=c.D+delay))
    blocked = delay is not None and delay <= 65000
    for symbol, expected in ((c.A, (None, None, "conflict") if blocked else (68, c.Q+500, None)),
                             (c.B, (65, c.Q+500, None))):
        log = world["messages"][symbol]
        assert c.tape.read(c.Q, c.Q+5000, log[0]["stream"], log) == expected
    with patch.object(c, "_world", return_value=world) as provider:
        try:
            result = store.reveal(name, expected_pin=pin)
        except ValueError as exc:
            assert blocked
            if baseline:
                assert str(exc) == "Broken tape portion (conflict): " + tick["stream"]
            else:
                assert isinstance(exc, d.TapeConflict)
        else:
            assert not blocked
        provider.assert_called_once()
    assert d.inventory(folder/"plan") == plan
    stage = folder/"outcome"
    journal = stage/"journal"
    raw = (journal/"trial"/"outcome.json").read_bytes()
    assert json.loads(raw)["future"] == world
    assert json.loads((journal/"released").read_bytes())[1]["outcome_sha256"] == d.digest(raw)
    stamp = d.inventory(root)
    reopened = d.Episodes(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        kind, label = d._episode_status(reopened, name)
        if blocked:
            assert kind == "failed" and ("неполная запись" if baseline else "конфликт цен") in label
            assert not (stage/"screen").exists() and not (anchors/"outcome").exists()
            assert not (store.disclosures/name/"complete").exists()
            assert (anchors/"tape-conflict").exists() == (not baseline)
            for action in (reopened.read, reopened.reveal):
                try:
                    action(name)
                except (d.IncompleteSave if baseline else d.TapeConflict) as exc:
                    if not baseline:
                        assert exc.symbol == c.A and exc.seq == 6 and exc.prices == (68, 69)
                else:
                    raise AssertionError("Refusal bypassed")
        else:
            assert kind == "closed"
            pin2, result2, opened, report = reopened.read(name)
            assert (pin2, result2, opened) == (pin, result, before)
            summary = report["single_case"]
            assert [summary["values"][r]["net"] for r in c.ROLES] == [6, -7, 0]
            assert [p["delta"] for p in summary["pairs"]] == [13, 6, -7]
            assert not (anchors/"tape-conflict").exists()
        future.assert_not_called()
    assert stamp == d.inventory(root)
    print(delay, label)
    if not blocked:
        return (d.content(opened, report), *(stage.joinpath("screen", "after."+ext).read_text(encoding="utf-8")
                                            .replace(pin, "PIN").replace(result, "RESULT")
                                            .replace(pin[:12], "PIN").replace(result[:12], "RESULT")
                                            for ext in ("svg", "html")))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        outputs = [exercise(Path(tmp)/str(t), t) for t in (None, 64999, 65000, 65001)]
        assert outputs[0] == outputs[-1] and outputs[1:3] == [None, None]

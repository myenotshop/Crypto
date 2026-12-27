"""Offline. python -I -B m1_price_clock.py tools/enot-eval [--baseline]."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def exercise(root, delay=None, changed=None):
    store = d.Episodes(root)
    trade, obs = c.trade, c.fx.obs
    def deliver(*args, **kw):
        tick = trade(*args, **kw)
        if tick["symbol"] == c.B:
            if tick["seq"] == 4 and delay is not None:
                tick["got_ms"] = c.T+delay
            if tick["seq"] == changed:
                tick["price"] += 1
        return tick

    def quote(value, event, *args, **kw):
        if changed == "both" and value == 70 and event in (c.T+100, c.T+1100):
            value += 1
        return obs(value, event, *args, **kw)

    refused = (delay in (221, 1000) or changed == "both") and not baseline
    with patch.object(c, "trade", deliver), patch.object(c.fx, "obs", quote):
        selection = d._fixture_minute()
        score = selection["measured"][c.B]
        if delay == 1001:
            assert score["status"] == "no_data"
            try:
                store.new()
            except ValueError as error:
                print(delay, score, str(error))
                return
            raise AssertionError("Incomplete selection accepted")
        assert score["value"] == (288 if changed in (2, 4) else 287)
        assert score["available_ms"] == c.T + (delay or 10)
        try:
            name = store.new()
        except ValueError as error:
            assert refused and isinstance(error, d.PriceOriginRefused), error
            name = error.name
        else:
            assert not refused
    folder, anchors = store.paths(name)
    journal = folder/"plan"/"journal"
    assert (journal/"minute").read_bytes() == selection["proof"]
    stamp = d.inventory(root)
    fresh = d.Episodes(root)
    if refused:
        for call in (fresh.read, fresh.reveal):
            try:
                call(name)
            except d.PriceOriginRefused as problem:
                assert problem.symbol == c.B and problem.seq == 4
                assert problem.received - problem.available == (delay or -14970)-220
            else:
                raise AssertionError("Refused plan reused")
        assert not (folder/"outcome").exists() and not (anchors/"plan").exists()
        assert d._episode_status(fresh, name)[0] == "none"
        print(delay, changed, "refused")
    else:
        pin, result, before, report = fresh.read(name)
        assert result is report is None and pin and before["row"]["decision_ms"] == c.T+1500
        point = before["minutes"][c.B][-1]
        source = before["snapshot"]["candidates"][1]["inputs"]["price"]
        payload = c.trial._plan(journal/"trial", before["row"]["plan_pin"])["input"]
        candidate = payload["candidates"][1]
        quote = candidate["confirmation"]
        assert point == (45000, 4, 71 if changed == 4 else 70, 1)
        assert candidate["symbol"] == c.B and source["source"] == "synthetic"
        assert source["value"] == quote["value"] == (71 if changed in (4, "both") else 70)
        assert (source["available_ms"], quote["available_ms"]) == (c.T+220, c.T+1220)
        assert c.tape.AGE == 2000 and before["row"]["decision_ms"]-(c.T-15000) == 16500
        if not baseline:
            for ext in ("svg", "html"):
                text = (folder/"plan"/"screen"/("before."+ext)).read_text(encoding="utf8")
                assert "Синтетика" in text and "№4" in text and "16500 мс" in text
                assert f"получена {1500-(delay or -14970)} мс" in text
        print(delay, changed, point[2], source["value"], score["value"], "accepted")
    assert stamp == d.inventory(root)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch.object(c, "_world", side_effect=AssertionError) as provider:
        for lag in (None, 219, 220, 221, 1000, 1001):
            exercise(Path(tmp)/str(lag), delay=lag)
        for change in (2, 4, "both"):
            exercise(Path(tmp)/str(change), changed=change)
        provider.assert_not_called()

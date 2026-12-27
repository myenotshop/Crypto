"""Offline. python -I -B quote_clock.py tools/enot-eval [--baseline]."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def exercise(root, offset):
    obs = c.fx.obs
    store = d.Episodes(root)
    valid = offset in (-100, -1, 0)

    def change(value, event, *args, **kwargs):
        item = obs(value, event, *args, **kwargs)
        if value == 70 and event == c.T+1100:
            assert item["verified_ms"] == c.D-100
            item["verified_ms"] = c.D+offset if offset is not None else None
        return item

    with patch.object(c.fx, "obs", change):
        try:
            name = store.new()
        except ValueError as error:
            assert not valid
            if baseline:
                assert str(error) == "Unverified quote refusal"
            else:
                assert isinstance(error, d.QuoteUnconfirmed)
            name, = store.names()
        else:
            assert valid
    folder, anchors = store.paths(name)
    trial = folder/"plan"/"journal"/"trial"
    raw = (trial/"plan.json").read_bytes()
    pin = d.digest(raw)
    plan = c.trial._plan(trial, pin)
    a, b = c.trial._role_input(plan["input"])["candidates"]
    proof, = plan["quote_evidence"][c.B]["alternatives"]
    tick = proof["quote"]
    assert (tick["value"], tick["event_ms"], tick["available_ms"]) == (70, c.D-400, c.D-280)
    assert tick["verified_ms"] == (c.D+offset if valid else None)
    assert b["confirmation_state"] == ("ok" if valid else "unverified")
    cards = c.trial._read(trial, pin, plan)
    assert len(cards) == 6
    group = [x for x in cards if x["row"]["symbol"] == c.B]
    assert {x["row"]["actor"] for x in group} == set(c.ROLES)
    stamp = d.inventory(root)
    fresh = d.Episodes(root)
    flag, label = d._episode_status(fresh, name)
    assert not (folder/"outcome").exists()
    if valid:
        assert flag == "plan" and b["confirmation"]["value"] == 70
        assert b["confirmation"]["verified_ms"] == c.D+offset
        assert all(x["row"]["action"] != "unknown" for x in group)
        assert f"проверено {-offset} мс" in str(d.content(*fresh.read(name)[2:]))
    else:
        assert b["confirmation"] is None and not (anchors/"plan").exists()
        assert all(x["status"] == "insufficient" and x["row"]["action"] == "unknown"
                   and x["row"]["confirmation"] is None for x in group)
        if baseline:
            assert flag == "failed" and not list(anchors.iterdir())
        else:
            assert flag == "none" and c.B in label and "280 мс" in label and "не подтверждена" in label
        for call in (fresh.read, fresh.reveal):
            try:
                call(name)
            except (d.IncompleteSave if baseline else d.QuoteUnconfirmed):
                pass
            else:
                raise AssertionError("Unconfirmed quote admitted")
    assert d.inventory(root) == stamp
    print(offset, flag, label)
    return raw, (a, [(x["row"]["actor"], x["row"]["action"], x["status"])
                     for x in cards if x["row"]["symbol"] == c.A])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch.object(c, "_world", side_effect=AssertionError) as future:
        results = [exercise(Path(tmp)/str(t), t) for t in (-100, -1, 0, 1, None, -281)]
        assert results[3][0] == results[4][0] == results[5][0]
        assert all(x[1] == results[0][1] for x in results)
        future.assert_not_called()

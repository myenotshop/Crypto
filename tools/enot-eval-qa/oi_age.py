"""Offline. python -I -B oi_age.py tools/enot-eval [--baseline]."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d
import capital

c = d.case
baseline = "--baseline" in sys.argv


def exercise(root, age, value=900):
    store = d.Episodes(root)
    obs = c.fx.obs
    limit = c.trial.j.LIMITS["scalp"]["oi"]
    assert limit == 15000

    def observe(number, event, *args, **kw):
        item = obs(number, event, *args, **kw)
        if number == 900 and event == c.T+100:
            item.update(event_ms=c.D-age, value=value)
        return item

    with patch.object(c.fx, "obs", observe):
        try:
            name = store.new()
        except ValueError as error:
            name, = store.names()
            if value == 699:
                assert isinstance(error, d.PriorityRefused)
            elif baseline:
                assert age > limit and str(error) == "Unverified quote refusal"
            else:
                assert age > limit and isinstance(error, d.InputRefused)
        else:
            assert age <= limit and value == 900
    folder, anchors = store.paths(name)
    trial = folder/"plan"/"journal"/"trial"
    pin = d.digest((trial/"plan.json").read_bytes())
    plan = c.trial._plan(trial, pin)
    raw = plan["source"][1]
    packet = plan["input"]
    assert packet["limits"]["oi"] == limit
    tick = raw["candidates"][0]["inputs"]["oi"]
    assert tick["value"] == value and tick["event_ms"] == c.D-age
    assert (tick["available_ms"], tick["verified_ms"]) == (c.T+220, c.T+400)
    assert raw["at_ms"]-tick["event_ms"] == age-500 <= limit
    actual = capital.select(capital.Batch(raw, c.D, 2000, limit, 1))
    a, b = c.trial._role_input(packet)["candidates"]
    assert a["symbol"] == c.A and b["symbol"] == c.B and b["inputs"]["oi"]["value"] == 700
    cards = c.trial._read(trial, pin, plan)
    group = [x for x in cards if x["row"]["symbol"] == c.A]
    assert {x["row"]["actor"] for x in group} == set(c.ROLES)
    stamp = d.inventory(root)
    fresh = d.Episodes(root)
    flag, label = d._episode_status(fresh, name)
    if age > limit:
        assert a["inputs"]["oi"] is None and actual[c.SID, c.A] == ("oi_stale", None, None)
        assert all(x["status"] == "insufficient" and x["row"]["action"] == "unknown" for x in group)
        body = json.loads((trial/"local.json").read_bytes())["body"]
        assert json.loads(body["response_json"])[c.A]["action"] == "idea"
        assert not (folder/"outcome").exists() and not (anchors/"plan").exists()
        if baseline:
            assert flag == "failed" and not list(anchors.iterdir())
        else:
            assert flag == "none" and "15001" in label and c.A in label
            for call in (fresh.read, fresh.reveal):
                try:
                    call(name)
                except d.InputRefused as exc:
                    assert exc.differences == [(c.A, "oi", "stale", age, limit)]
                else:
                    raise AssertionError("Stale OI admitted")
    elif value == 699:
        assert flag == "none" and "699" in label and a["inputs"]["oi"]["value"] == value
    else:
        assert flag == "plan" and a["inputs"]["oi"]["value"] == value
        assert f"OI · возраст {age} из {limit} мс" in str(d.content(*fresh.read(name)[2:]))
    assert d.inventory(root) == stamp
    print(age, value, flag, label)
    return b


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch.object(c, "_world", side_effect=AssertionError) as future:
        results = [exercise(Path(tmp)/str(age), age) for age in (1400, 14999, 15000, 15001)]
        assert all(x == results[0] for x in results)
        exercise(Path(tmp)/"lower", 1400, 699)
        future.assert_not_called()

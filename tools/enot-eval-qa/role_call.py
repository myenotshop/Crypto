"""Offline. python -I -B role_call.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def exercise(home, mode, mismatch=False):
    run, obs = c.trial.run, c.fx.obs
    store = d.Episodes(home)
    calls = []

    def simulated(folder, pin, role, callback):
        def reply(payload):
            calls.append(role)
            if role == "A":
                if mode == "timeout":
                    raise TimeoutError
                if mode == "error":
                    raise RuntimeError("fixture")
            return callback(payload)
        return run(folder, pin, role, None if role == "A" and mode == "unavailable" else reply)

    def quote(value, at, *args, **kw):
        if mismatch and at == c.T+1100 and value == 60:
            value += 1
        return obs(value, at, *args, **kw)

    with patch.object(c.trial, "run", simulated), patch.object(c.fx, "obs", quote):
        try:
            name = store.new()
        except ValueError as error:
            assert mode is not None
            if baseline:
                if mismatch:
                    assert isinstance(error, d.QuoteMismatch)
                else:
                    assert "incomplete_decisions" in str(error)
            else:
                assert isinstance(error, d.RoleFailure)
            name, = store.names()
        else:
            assert mode is None
    assert calls == (["local", "B"] if mode == "unavailable" else list(c.ROLES))
    folder, anchors = store.paths(name)
    trial = folder/"plan"/"journal"/"trial"
    raw = (trial/"plan.json").read_bytes()
    pin = d.digest(raw)
    plan = c.trial._plan(trial, pin)
    cards = c.trial._read(trial, pin, plan)
    assert len(cards) == 6
    body = json.loads((trial/"A.json").read_bytes())["body"]
    assert body["failure"] == mode and body["interrupted"] is False
    assert (trial/"A.started").exists() == (mode != "unavailable")
    assert [x["status"] for x in cards if x["row"]["actor"] == "B"] == ["pass", "pass"]
    group = [x for x in cards if x["row"]["actor"] == "A"]
    capacity = c.linked.capacity([(trial, pin)])
    assert capacity["A"]["gaps"] == (2 if mode else 0) and not capacity["B"]["gaps"]
    assert capacity["local"]["gaps"] == int(mismatch)
    stamp = d.inventory(home)
    fresh = d.Episodes(home)
    with patch.object(c.trial, "run", side_effect=AssertionError) as repeat:
        flag, label = d._episode_status(fresh, name)
        if mode is None:
            assert flag == "plan" and [x["status"] for x in group] == ["pass", "idea"]
            fresh.read(name)
        else:
            assert json.loads(body["response_json"]) == {}
            assert all(x["status"] == mode and x["row"]["action"] == "unknown" for x in group)
            assert not (anchors/"plan").exists() and not (folder/"outcome").exists()
            if baseline:
                rejection = d.QuoteMismatch if mismatch else d.IncompleteSave
                assert flag == ("none" if mismatch else "failed")
            else:
                rejection = d.RoleFailure
                assert flag == "none" and label.count(c.NAMES["A"]) == 1
                assert ("котировка 61" in label) == mismatch
            for call in (fresh.read, fresh.reveal):
                try:
                    call(name)
                except rejection:
                    pass
                else:
                    raise AssertionError("Failed role admitted")
        repeat.assert_not_called()
    assert stamp == d.inventory(home)
    print(mode, calls, flag, label)
    return raw, [x for x in cards if x["row"]["actor"] != "A"]


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch.object(c, "_world", side_effect=AssertionError) as future:
        result = [exercise(Path(tmp)/str(mode), mode) for mode in (None, "unavailable", "timeout", "error")]
        assert all(x == result[0] for x in result)
        exercise(Path(tmp)/"mixed", "timeout", True)
        future.assert_not_called()

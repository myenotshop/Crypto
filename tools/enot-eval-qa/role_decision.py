"""Offline. python -I -B role_decision.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def exercise(home, mode):
    policy = c._policy
    store = d.Episodes(home)

    def change(role, *args):
        response = policy(role, *args)
        if role == "B":
            if mode == "absent":
                del response[c.B]
            elif mode == "null":
                response[c.B] = None
            elif mode == "malformed":
                del response[c.B]["reason"]
        return response

    with patch.object(c, "_policy", change):
        try:
            name = store.new()
        except ValueError as error:
            assert mode != "control"
            if baseline or mode == "malformed":
                assert "incomplete_decisions" in str(error)
            else:
                assert isinstance(error, d.DecisionMissing)
            name, = store.names()
        else:
            assert mode == "control"
    folder, anchors = store.paths(name)
    trial = folder/"plan"/"journal"/"trial"
    raw = (trial/"plan.json").read_bytes()
    pin = d.digest(raw)
    plan = c.trial._plan(trial, pin)
    cards = c.trial._read(trial, pin, plan)
    assert len(cards) == 6
    body = json.loads((trial/"B.json").read_bytes())["body"]
    assert body["failure"] is None
    answer = json.loads(body["response_json"])
    assert answer[c.A]["action"] == "pass"
    assert (c.B not in answer) == (mode == "absent")
    assert (answer.get(c.B, False) is None) == (mode == "null")
    if mode == "malformed":
        assert answer[c.B] == {"action": "pass"}
    group = {x["row"]["actor"]: dict(x["row"], status=x["status"])
             for x in cards if x["row"]["symbol"] == c.B}
    last = group["B"]
    inputs = plan["input"]["candidates"][1]["inputs"]
    stamp = d.inventory(home)
    fresh = d.Episodes(home)
    flag, label = d._episode_status(fresh, name)
    if mode == "control":
        assert flag == "plan" and last["status"] == last["action"] == "pass"
        assert "отказ до движения" in str(d.content(*fresh.read(name)[2:]))
    else:
        assert last["status"] == "invalid" and last["action"] == "unknown"
        assert not (anchors/"plan").exists() and not (folder/"outcome").exists()
        if baseline:
            assert "отказ до движения" in d._intent_lines(group, inputs)[-1]
        else:
            try:
                d._intent_lines(group, inputs)
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid card presented as a decision")
        incomplete = baseline or mode == "malformed"
        if incomplete:
            assert flag == "failed" and not list(anchors.iterdir())
        else:
            assert flag == "none" and c.B in label and "нет решения" in label
        for call in (fresh.read, fresh.reveal):
            try:
                call(name)
            except (d.IncompleteSave if incomplete else d.DecisionMissing) as exc:
                if not incomplete:
                    assert exc.differences == [(c.B, "B", mode)]
            else:
                raise AssertionError("Missing decision admitted")
    assert stamp == d.inventory(home)
    print(mode, flag, label)
    others = [x for x in cards if (x["row"]["actor"], x["row"]["symbol"]) != ("B", c.B)]
    assert len(others) == 5
    return (raw, others), last


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch.object(c, "_world", side_effect=AssertionError) as future:
        result = [exercise(Path(tmp)/mode, mode) for mode in ("control", "absent", "null", "malformed")]
        assert all(x[0] == result[0][0] for x in result)
        assert result[1][1] == result[2][1] == result[3][1]
        future.assert_not_called()

"""Offline check of expiry boundaries and account invariance."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case


def window(args, name):
    w = d.Window.__new__(d.Window)
    w.tk, w.body, w.label, w.canvas = Mock(), Mock(), Mock(), Mock()
    with patch("tkinter.font.Font") as font:
        font.return_value.metrics.return_value = 18
        font.return_value.measure.return_value = 30
        w.draw(*args, name=name)
    return [r.args[1] for r in w.label.call_args_list]


def one(root, delta, baseline):
    s = d.Episodes(root)
    policy = c._policy
    def changed(role, candidates, values):
        answers = policy(role, candidates, values)
        if role == "local" and delta != 60001:
            answers[c.A]["expires_ms"] = c.D + delta
        return answers
    with patch.object(c, "_policy", changed), patch.object(c, "_world", side_effect=AssertionError) as future:
        try:
            name = s.new()
        except ValueError as exc:
            assert delta <= 0
            if not baseline:
                assert type(exc) is d.ExpiredIdea
            print(delta, "blocked", str(exc))
            name, = s.names()
            folder, anchors = s.paths(name)
            assert not (folder/"outcome").exists() and not (anchors/"plan").exists()
            trial = folder/"plan"/"journal"/"trial"
            pin = d.digest((trial/"plan.json").read_bytes())
            plan = c.trial._plan(trial, pin)
            card = c.trial._read(trial, pin, plan)[0]
            assert card["status"] == "invalid" and card["row"]["expires_ms"] is None
            future.assert_not_called()
            return None
        assert delta > 0
        args = s.read(name)
        before = args[2]
        folder = s.paths(name)[0]
        trial = folder/"plan"/"journal"/"trial"
        pin = before["row"]["plan_pin"]
        plan = c.trial._plan(trial, pin)
        row, = [t["row"] for t in c.trial._read(trial, pin, plan)
                if t["row"]["actor"] == "local" and t["row"]["symbol"] == c.A]
        assert row["expires_ms"] == c.D + delta
        if delta == 60001:
            for off in (-1, 0, 1):
                at = row["expires_ms"] + off
                test = dict(row, at_ms=at, _recorded_ms=at, _clock="injected", _seq=3)
                view = c.trial.card_view(test, [plan["source"][1]])
                print(off, view["blocked"])
                assert ("expired" in view["blocked"]) == (off >= 0)
                assert not view["usable_then"]
        first = window(args, name)
        future.assert_not_called()
    result = s.reveal(name)
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError):
        reopened = d.Episodes(root).read(name)
        assert reopened[1] == result and reopened[2] == before
        second = window(reopened, name)
    assert d.inventory(root) == stamp
    html = [(folder/stage/"screen"/(page+".html")).read_text(encoding="utf8")
            for stage, page in (("plan", "before"), ("outcome", "before"), ("outcome", "after"))]
    assert html[0] == html[1]
    for text in [*html, *("\n".join(w) for w in (first, second))]:
        marker = f"Енот · срок идеи до +{delta} мс от решения, не включая границу."
        assert text.count(marker) == (0 if baseline else 1 + int(delta == 60001))
        assert ("Срок идеи не закрывает позицию" in text) == (not baseline)
    accounts = reopened[3]["single_case"]["values"]
    local = accounts["local"]
    path = [(r["at_ms"]-c.D, r["after"]) for r in local["ledger"]]
    print(delta, local["net"], path)
    assert local["net"] == 6 and path == [(0, 40), (0, 40), (60500, 107)] and local["ledger"][1]["action"] == "skip"
    return {k: v["ledger"] for k,v in accounts.items()}


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    with TemporaryDirectory() as tmp:
        ledgers = [one(Path(tmp)/str(delta), delta, "--baseline" in sys.argv)
                   for delta in (60001, -1, 0, 1, 59999, 60000, 60500, 3600000)]
        assert all(x == ledgers[0] for x in ledgers if x is not None)


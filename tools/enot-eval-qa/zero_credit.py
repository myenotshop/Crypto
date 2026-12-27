"""Offline. python -I -B zero_credit.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


CASES = (("normal", 1), ("held-b", 1), ("unconfirmed", 1), ("unconfirmed", 2))


def plans(store):
    names = []
    prepare = c.prepare
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        for mode, _ in CASES:
            with patch.object(c, "prepare", lambda r: prepare(r, mode)):
                names.append(store.new())
        originals = [store.read(n)[2] for n in names]
        for p in originals:
            assert d.content(p, None) == d.content(originals[0], None)
            for role in c.ROLES:
                p["row"]["originals"][role].pop("receipt")
        assert all(p == originals[0] for p in originals)
        future.assert_not_called()
    return names


def exercise(store, name, mode, price):
    folder = store.paths(name)[0]
    plan = d.inventory(folder/"plan")
    world = c._world("demo")
    world["messages"][c.B][-2]["price"] = price
    with patch.object(c, "_world", return_value=world):
        seal = store.reveal(name)
    stamp = d.inventory(store.home)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        _, result, before, report = d.Episodes(store.home).read(name)
        future.assert_not_called()
    assert seal == result and stamp == d.inventory(store.home) and plan == d.inventory(folder/"plan")
    stage = folder/"outcome"
    _, contract, tape = d._released_tape(stage/"journal", result)
    assert tape == world["messages"]
    assert c.tape.read(c.Q, contract["cut_ms"], contract["streams"][c.B], tape[c.B]) == (price, c.D+60500, None)
    facts = report["snapshot_exit_evidence"]
    a = facts["roles"]["A"]
    pair, = [p for p in facts["pair_deltas"] if (p["left"],p["right"]) == ("A","B")]
    sold, held = mode=="normal", mode=="held-b"
    assert (a["cash_min"],a["cash_max"],a["cash"]) == (30,29+price,30 if price==1 else None)
    assert (a["fees_min"],a["fees_max"]) == (2 if sold else 1,1 if held else 2)
    assert (pair["cash"],pair["fees"],pair["net"]) == (
        -71 if price==1 else None, 2 if sold else 1 if held else None,-71 if sold else None)
    assert a["net"] == pair["net"]
    if sold or held:
        account = report["single_case"]["values"]["A"]
        assert account["state"] == ("closed" if sold else "withheld")
        rows = account["ledger"]
        assert [r["action"] for r in rows] == (["enter","exit"] if sold else ["enter"])
        if sold:
            assert (rows[-1]["before"],rows[-1]["after"],rows[-1]["fee"]) == (30,30,1)
    else:
        assert report["single_case"] is None
        rows = report["exit_facts"]["entries"]["A"]["rows"]
        assert {r["A"]["state"] for r in report["exit_facts"]["branches"].values()} == {"closed","withheld"}
        window = str((d._protection(report), c._conditional_lines(report), report.get("conditional_prices")))
        views = [window]
        for ext in ("html","svg"):
            views.append((stage/"screen"/("after."+ext)).read_text("utf8"))
            assert "Остаток точно 30" not in (stage/"screen"/("before."+ext)).read_text("utf8")
        for view in views:
            assert ("Исход зависит от допуска и цены" in view) == baseline
            assert (f"TEST-B#1 · цена {price} подтверждена +60500 мс" in view) != baseline
            assert ("Остаток точно 30" in view) == (not baseline and price==1)
            assert ("Разница с полным отказом по свободным средствам −71" in view) == (not baseline and price==1)
            assert "закрыта, свободно " + str(29+price) in view
    assert (rows[0]["locked"],rows[0]["after"],rows[0]["fee"]) == (70,30,1)
    print(mode, price, a["cash"], pair["cash"], pair["fees"], pair["net"])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        s = d.Episodes(Path(tmp))
        for name, (mode, price) in zip(plans(s), CASES, strict=True):
            exercise(s, name, mode, price)

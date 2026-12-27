"""Offline. python -I -B shared_exit.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


policy = c._policy
def single(role, candidates, values):
    a = policy(role, candidates, values)
    if role == "local":
        a[c.A] = c.decision("pass",c.D,60,"Снять первую заявку")
    return a


CASES = (("normal", "gap-b"), ("held-b", "demo"), ("held-b", "gap-b"))


def prepare_set(s):
    prepare = c.prepare
    names = []
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        for mode, _ in CASES:
            with patch.object(c, "_policy", single), patch.object(c, "prepare", lambda r: prepare(r, mode)):
                names.append(s.new())
        original = [s.read(n)[2] for n in names]
        for p in original:
            assert d.content(p, None) == d.content(original[0], None)
            for role in c.ROLES:
                p["row"]["originals"][role].pop("receipt")
        assert original[0] == original[1] == original[2]
        future.assert_not_called()
    return names


def exercise(s, name, mode, path):
    held = mode == "held-b"
    folder = s.paths(name)[0]
    plan = d.inventory(folder/"plan")
    world = c._world(path)
    with patch.object(c, "_world", return_value=world):
        result = s.reveal(name)
    stage = folder/"outcome"
    stamp = d.inventory(s.home)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        _, seal, before, report = d.Episodes(s.home).read(name)
        future.assert_not_called()
    assert seal == result and stamp == d.inventory(s.home) and plan == d.inventory(folder/"plan")
    _, contract, tape = d._released_tape(stage/"journal", result)
    assert tape == world["messages"]
    price = c.tape.read(c.Q, contract["cut_ms"], contract["streams"][c.B], tape[c.B])
    assert price == ((65, c.D+60500, None) if path == "demo" else (None, None, "no_boundary"))
    summary = report["single_case"]
    a, b, no = [summary["values"][r] for r in c.ROLES]
    assert no["net"] == no["fees"] == 0 and not no["ledger"]
    check, = report["credit_checks"]
    assert check["price_ms"] == price[1] and check["earliest_credit_ms"] is None
    assert check["permission_ms"] == (None if held else c.D+60100)
    assert report["planned_exits"][0]["status"] == ("denied" if held else "allowed")
    evidence = report["snapshot_exit_evidence"]
    for role in ("local", "A"):
        v = summary["values"][role]
        entry, = v["ledger"]
        assert v["net"] is None and v["state"] == ("withheld" if held else "missing_exit")
        assert (entry["action"], entry["locked"], entry["after"], entry["fee"]) == ("enter", 70, 30, 1)
        fact = evidence["roles"][role]
        assert [fact[k] for k in ("cash_min","cash_max","fees_min","fees_max")] == [30,30 if held else None,1,1 if held else 2]
    pair, = [p for p in evidence["pair_deltas"] if (p["left"],p["right"]) == ("local","A")]
    assert (pair["cash"],pair["fees"],pair["net"]) == ((0,0,None) if held else (None,None,None))
    assert not summary["pairs"] if held else summary["pairs"] == [dict(left="local",right="A",delta=0,conditional=True)]
    cards = d.content(before, report)[2]
    views = [str((cards, d._comparison_lines(report,cards), d._pair_context(report,cards,named=True)))]
    context = ("Остатки и комиссии равны. Чистые итоги неизвестны." if held else
               "Разница 0 только если обе роли продали по одной цене. Прибыль неизвестна.")
    quote = ("Цена 65 подтверждена +60500 мс · продажи нет" if path=="demo" else
             "При запрете цена выхода также не доказана к +65000 мс")
    for ext in ("html","svg"):
        views.append((stage/"screen"/("after."+ext)).read_text("utf8"))
        assert context not in (stage/"screen"/("before."+ext)).read_text("utf8")
    for i, view in enumerate(views):
        assert (context in view) != baseline
        if held:
            assert (quote in view) != baseline
            assert "Выход запрещён" in view and "при общей цене исполнения" not in view
        else:
            assert ("Допуск выхода подтверждён +60100 мс" in view) == (not baseline or i == 0)
            assert "при общей цене исполнения" in view
        assert "Зачислено +" not in view and "Одна сделка на двух виртуальных счетах" not in view
    print(mode, path, price, pair["cash"], pair["fees"], summary["pairs"])


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        store = d.Episodes(Path(tmp))
        for name, (mode, path) in zip(prepare_set(store), CASES, strict=True):
            exercise(store, name, mode, path)

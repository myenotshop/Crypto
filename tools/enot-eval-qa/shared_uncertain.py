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


def run(home, shared, path):
    store = d.Episodes(home)
    prepare = c.prepare
    with patch.object(c, "_policy", single if shared else policy), patch.object(
            c, "prepare", lambda r: prepare(r, "unconfirmed")), patch.object(
            c, "_world", side_effect=AssertionError):
        name = store.new()
        pin = store.read(name)[0]
    folder = store.paths(name)[0]
    stamp = d.inventory(folder/"plan")
    with patch.object(c, "_world", return_value=c._world(path)):
        receipt = store.reveal(name)
    assert stamp == d.inventory(folder/"plan")
    stamp = d.inventory(home)
    with patch.object(c, "_world", side_effect=AssertionError):
        saved, result, _, report = d.Episodes(home).read(name)
        assert (saved, result) == (pin, receipt)
        try:
            store.reveal(name)
        except ValueError:
            pass
        else:
            raise AssertionError("Unexpected disclosure")
    assert d.inventory(home) == stamp and report["status"] == "unproven_exit"
    facts = report["exit_facts"]
    evidence = report["snapshot_exit_evidence"]
    pair, = [p for p in evidence["pair_deltas"] if (p["left"],p["right"]) == ("local","A")]
    assert all(evidence["roles"][r]["net"] is None for r in ("local","A"))
    assert all(pair[k] is None for k in ("cash","fees","net"))
    observed = {(b["local"]["cash"], b["A"]["cash"], b["local"]["fees"], b["A"]["fees"])
                for b in facts["branches"].values()}
    if shared:
        assert pair["common_reserves"] == [c.B]
        assert pair["if_same_execution"]["cash"] == pair["if_same_execution"]["fees"] == 0
        expected = {(30,30,1,1), (94,94,2,2) if path=="demo" else (None,None,None,None)}
        for b in facts["branches"].values():
            assert b["local"] == b["A"] and b["local"]["minimum"] >= 30
    else:
        expected = {(40,30,1,1),(40,94,1,2),(107,30,2,1),(107,94,2,2)}
    print(shared, path, observed)
    assert observed == expected and len(facts["branches"]) == len(expected)
    marker = "Общая покупка TEST-B#1 · одно наблюдение"
    for ext in ("html", "svg"):
        screen = folder/"outcome"/"screen"
        page = (screen/("after."+ext)).read_text(encoding="utf8")
        assert marker not in (screen/("before."+ext)).read_text(encoding="utf8")
        assert page.count(marker) == int(shared and not baseline)
        if shared and not baseline:
            assert "Чистый итог каждого счёта неизвестен" in page
            assert "Если выход запрещён · у обоих по 30 · комиссия каждого 1" in page
            if path == "demo":
                assert "Если продажа разрешена · у обоих по 94 · комиссии каждого 2" in page
                assert "В обоих вариантах разница свободных средств 0, разница комиссий 0" in page
                assert page.count("TEST-B#1 · цена 65 подтверждена") == 1
            else:
                assert "При допуске обе разницы равны нулю только при одинаковом исполнении" in page
                assert "В обоих вариантах разница" not in page


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        for shared, path in ((True,"demo"), (True,"gap-b"), (False,"demo")):
            run(Path(tmp)/(str(shared)+path), shared, path)

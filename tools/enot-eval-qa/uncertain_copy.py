"""Offline. python -I -B uncertain_copy.py tools/enot-eval [--baseline]."""
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def stamp(path):
    return d.inventory(path), {p: p.stat().st_mtime_ns for p in path.rglob("*") if p.is_file()}


def exercise(root):
    prepare = c.prepare
    source = d.Episodes(root/"plan")
    with patch.object(c, "prepare", lambda r: prepare(r, "unconfirmed")):
        name = source.new()
    pin = source.read(name)[0]
    stores, seals = {}, {}
    expected = {"one": ("точно 30", 1, 30, 30),
                "two": ("30 или 31", 2, None, 31),
                "gap": ("не ниже 30, верх неизвестен", None, None, None)}
    for k, (_, price, cash, high) in expected.items():
        store = stores[k] = d.Episodes(shutil.copytree(source.home, root/k))
        plan = store.paths(name)[0]/"plan"
        saved = stamp(plan)
        world = c._world("demo" if price else "gap-b")
        if price:
            world["messages"][c.B][-2]["price"] = price
        with patch.object(c, "_world", return_value=world):
            seals[k] = store.reveal(name)
        assert saved == stamp(plan)
        key, result, _, report = store.read(name)
        assert key == pin and result == seals[k] and report["single_case"] is None
        evidence = report["snapshot_exit_evidence"]
        leader = evidence["roles"]["A"]
        assert [leader[x] for x in ("cash_min","cash_max","cash","fees_min","fees_max","net")] == [30,high,cash,1,2,None]
        delta, = [p for p in evidence["pair_deltas"] if (p["left"],p["right"]) == ("A","B")]
        assert delta["cash"] == (-71 if cash == 30 else None)
        assert {a["local"]["cash"] for a in report["exit_facts"]["branches"].values()} == {40,107}
        _, contract, rows = d._released_tape(store.paths(name)[0]/"outcome"/"journal", result)
        assert rows == world["messages"]
        quote = c.tape.read(c.Q, contract["cut_ms"], contract["streams"][c.B], rows[c.B])
        assert quote == ((price,c.D+60500,None) if price else (None,None,"no_boundary"))
    assert len(set(seals.values())) == 3
    stores["copy"] = d.Episodes(shutil.copytree(root/"one", root/"copy"))
    original = stamp(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        for k in ("two","gap","copy"):
            for a,b in (("one",k),(k,"one")):
                state, message = d._compare_episode(stores[a], stores[b], name)
                print(a,b,state)
                if k == "copy":
                    assert state == "match"
                    continue
                assert state == "conflict" and "Сохраните обе копии" in message
                assert f"Текущий исход · {seals[a]}" in message and f"Во второй папке · {seals[b]}" in message
                assert ("Недостаточно данных" in message) == baseline
                if not baseline:
                    assert "Лидер оборота · TEST-B#1" in message
                    assert "TEST-A#1" not in message and "Полный отказ" not in message
                    for side,key in (("Текущая",a),("Вторая",b)):
                        cash, price = expected[key][:2]
                        line, = [s for s in message.splitlines() if s.startswith(side+" ·")]
                        assert f"свободно {cash}" in line
                        assert (f"цена выхода {price} подтверждена +60500 мс" if price else
                                "цена выхода не подтверждена") in line
        for store in stores.values():
            try:
                store.reveal(name)
            except ValueError:
                pass
            else:
                raise AssertionError("Second reveal")
        future.assert_not_called()
    assert stamp(root) == original


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        exercise(Path(tmp))

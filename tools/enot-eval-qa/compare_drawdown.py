"""Offline. python -I -B compare_drawdown.py tools/enot-eval [--baseline]."""
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def exercise(root):
    origin = d.Episodes(root/"plan")
    name = origin.new()
    accounts = {}
    for label in ("even", "flat", "reverse", "clock", "late", "gap-b"):
        store = d.Episodes(shutil.copytree(origin.home, root/label))
        w = c._world(label if label in ("reverse", "gap-b") else "even")
        tick = w["messages"][c.B][4]
        if label == "flat":
            tick["price"] = 70
        if label in ("clock", "late"):
            tick["received_ms"] += 1 if label == "clock" else 5001
        with patch.object(c, "_world", return_value=w) as provider:
            store.reveal(name)
            provider.assert_called_once()
    shutil.copytree(root/"even", root/"clone")
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        first = d.Episodes(root/"even")
        key, result, _, report = first.read(name)
        ref = report["single_case"]
        for label in ("even", "flat", "clone", "reverse", "clock", "late", "gap-b"):
            other = d.Episodes(root/label)
            pin, code, _, data = other.read(name)
            assert key == pin and (result == code) == (label in ("even", "clone"))
            summary = data["single_case"]
            values = summary["values"]
            a = values["A"]
            accounts[label] = a["valuation"]["drawdown"]
            print(label, [values[r]["net"] for r in c.ROLES], accounts[label])
            if label in ("flat", "even", "clone", "clock", "late"):
                assert [values[r]["net"] for r in c.ROLES] == [6, 0, 0]
                assert summary["pairs"] == ref["pairs"]
                for role in c.ROLES:
                    assert values[role]["ledger"] == ref["values"][role]["ledger"]
                assert a["valuation"]["nodes"][2]["equity"] == (
                    100 if label == "flat" else None if label == "late" else 60)
                assert [values[r]["valuation"]["drawdown"]["exact"] for r in c.ROLES] == [
                    9, 1 if label == "flat" else None if label == "late" else 41, 0]
            if label == "even":
                continue
            for reverse in (False, True):
                left, right = (other, first) if reverse else (first, other)
                x, y = (code, result) if reverse else (result, code)
                with patch.object(left, "read", wraps=left.read) as l, patch.object(right, "read", wraps=right.read) as r:
                    status, message = d._compare_episode(left, right, name, displayed=(key, x))
                    l.assert_called_once_with(name)
                    r.assert_called_once_with(name)
                if label == "clone":
                    assert status == "match"
                    continue
                assert status == "conflict" and x in message and y in message
                if baseline:
                    assert "Лидер оборота" not in message and "просадка" not in message.lower()
                elif label == "flat":
                    assert "Лидер оборота" in message and "Енот ·" not in message
                    a1, a2 = (1, 41) if reverse else (41, 1)
                    for side, dd in (("Текущая", a1), ("Вторая", a2)):
                        assert f"{side} · чистыми 0 · Просадка {dd} ·" in message
                elif label == "clock":
                    assert "совпадают" in message and "разные исходы" in message
                elif label == "reverse":
                    assert "чистыми -9" in message and "чистыми +10" in message
                elif label == "late":
                    assert "Просадка от 1 · верх неизвестен" in message
                elif label == "gap-b":
                    assert "итог неизвестен" in message
        future.assert_not_called()
    assert stamp == d.inventory(root)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        exercise(Path(tmp))

"""Offline synthetic control for a single scheduled exit and its read-only warning."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case


def run(root, mode, resume=None):
    encode, prepare = c.as_bytes, c.prepare

    def scenario(items):
        if resume and isinstance(items, list) and any(
                isinstance(x, dict) and x.get("kind") == "stop_exit" for x in items):
            items = [dict(x) for x in items]
            evt = dict(kind="go_exit", uid=c.A, source=c.SOURCE, seq=2,
                       effective_ms=c.D+resume, got_ms=c.D+resume+100)
            if resume < 60000:
                items[-1]["last"] = 2
                items.insert(-1, evt)
            else:
                items.append(evt)
        return encode(items)

    s = d.Episodes(root)
    with patch.object(c, "prepare", lambda p: prepare(p, mode)), patch.object(c, "as_bytes", scenario):
        try:
            name = s.new()
        except ValueError as error:
            assert resume == 65000 and str(error) == "Outside registered capture", error
            print(mode, resume, error)
            return
    assert resume != 65000
    pin = s.read(name)[0]
    s.reveal(name)
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError) as future:
        again = d.Episodes(root)
        _, _, before, report = again.read(name)
        assert again.read(name)[3] == report
        for key in (pin, None):
            try:
                again.reveal(name, expected_pin=key)
            except ValueError as error:
                assert str(error) == "Already revealed", error
            else:
                raise AssertionError("duplicate reveal")
        future.assert_not_called()
    assert stamp == d.inventory(root)
    held = {"held": "local", "held-b": "A"}.get(mode) if resume != 50000 else None
    accounts = report["single_case"]["values"]
    for role, symbol, cash, net in (("local", c.A, 40, 6), ("A", c.B, 30, -7)):
        value = accounts[role]
        rows = value["ledger"]
        entry, = [r for r in rows if r["action"] == "enter"]
        assert entry["key"] == (c.SID, symbol) and entry["fee"] == 1 and entry["after"] == cash
        exits = [r for r in rows if r["action"] == "exit"]
        if role == held:
            assert value["state"] == "withheld" and value["net"] is None and not exits
            last = value["valuation"]["nodes"][-1]
            assert last["at_ms"] == c.D + 70000 and last["equity"] is None
            assert last["missing"] == [{"key": entry["key"], "reason": "exit_withheld"}]
        else:
            assert value["state"] == "closed" and value["net"] == net
            assert len(exits) == 1 and exits[0]["at_ms"] == c.D + 60500
    assert accounts["B"]["net"] == 0
    rows = d.content(before, report)[2]
    flagged = [role for role, row in zip(c.ROLES, rows, strict=True)
               if "Повторный выход не задан" in str(row[2])]
    assert flagged == ([held] if held and "--baseline" not in sys.argv else []), flagged
    print(mode, resume, held, flagged, "ok")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    for mode, delta in (("held", None), ("held-b", None), ("normal", None),
                        ("held", 50000), ("held", 60200), ("held", 65000)):
        with TemporaryDirectory() as tmp:
            run(Path(tmp)/"profile", mode, delta)


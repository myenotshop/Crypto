"""Check the fixed M1 example and a dip between valuation samples."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import subprocess
import sys

sys.path.insert(0, sys.argv[1])
import case_desktop as d
c = d.case


def dip():
    world = c._world("demo")
    tape = world["messages"][c.A]
    for r in tape[4:]:
        r["seq" if r["kind"] == "trade" else "last_seq"] += 1
    tape[4:4] = [dict(tape[0], price=30, seq=2, event_ms=c.D+14999, received_ms=c.D+15000),
                 dict(tape[1], last_seq=2, through_ms=c.D+15000, received_ms=c.D+15500)]
    return world


def verify(home, name, kind):
    s = d.Episodes(home)
    initial = d.inventory(s.home)
    with patch.object(c, "_world") as future:
        _, _, before, report = s.read(name)
        future.assert_not_called()
    assert d.inventory(s.home) == initial
    cards = d.content(before, report)[2]
    a = [100,94,92,96,103,104,107,107]
    b = [100,101,102,95,97,93,94,94]
    if kind == "gap":
        a[-2:] = [None,None]
    if kind == "mid-gap":
        a[2] = None
    if kind == "mid-gap-b":
        b[2] = None
    for role, card, path in zip(c.ROLES, cards, (a,b,[101]*8), strict=True):
        value = report["single_case"]["values"][role]["valuation"]
        assert [node["equity"] for node in value["nodes"]] == path
        known = [101] + [p for p in path if p is not None]
        low = max(max(known[:i+1])-p for i,p in enumerate(known))
        assert value["drawdown"] == dict(lower=low, upper=None if None in path else low,
                                          exact=None if None in path else low)
        inside = value.get("intrastep", {}).get("lower")
        if role=="local" and kind=="between":
            assert inside == 101-(101-60-1+30) == 31
        lines = [x for x in card[2] if "просад" in x.lower() or "шаг" in x or "оценк" in x]
        print(kind,role,low,inside,lines)


if __name__ == "__main__":
    assert __debug__
    if len(sys.argv)>2:
        verify(*sys.argv[2:])
    else:
        with TemporaryDirectory() as tmp:
            for kind in ("demo","mid-gap","mid-gap-b","gap","between"):
                s = d.Episodes(Path(tmp)/kind)
                name = s.new()
                world = dip() if kind == "between" else c._world(kind)
                with patch.object(c, "_world", return_value=world):
                    s.reveal(name)
                subprocess.check_call([sys.executable, "-I", "-B", __file__, sys.argv[1],
                                       str(s.home), name, kind])


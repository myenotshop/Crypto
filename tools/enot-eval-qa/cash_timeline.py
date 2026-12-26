"""Isolated synthetic exit evidence. Run against a reviewed tools/enot-eval."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d
c = d.case
CASES = {"demo": (500,100), "gap": (500,100), "swap": (200,500),
         "tie": (500,500), "late": (5001,100)}


def make(s, kind):
    quote, permission = CASES[kind]
    serialize = c.as_bytes
    def timing(value):
        if isinstance(value,list) and value and isinstance(value[-1],dict):
            mark = value[-1]
            if mark.get("source")==c.SOURCE and mark.get("through_ms")==c.Q:
                value = [*value[:-1],dict(mark,got_ms=c.Q+permission)]
        return serialize(value)
    with patch.object(c, "as_bytes", timing):
        name = s.new()
    path = c._world("gap" if kind=="gap" else "demo")
    for tape in path["messages"].values():
        if tape[-1]["through_ms"] == c.Q:
            tape[-1]["received_ms"] = c.Q+quote
    with patch.object(c, "_world", return_value=path):
        s.reveal(name)
    return name


def check(s, name):
    inventory = d.inventory(s.home)
    with patch.object(c,"_world") as future:
        _, _, b, r = s.read(name)
        future.assert_not_called()
    assert inventory == d.inventory(s.home)
    journal = s.sessions/name/"outcome"/"journal"
    tapes = json.loads((journal/"trial"/"outcome.json").read_bytes())["future"]["messages"]
    permit = json.loads((journal/"listings").read_bytes())[-1]["got_ms"]
    rows = []
    for role in c.ROLES:
        account = r["single_case"]["values"][role]
        ledger = account["ledger"]
        balances = [next((e["after"] for e in reversed(ledger) if e["at_ms"]<=c.D+dt),101)
                    for dt in (60000,60499,60500)]
        assert balances[:2] == [{"local":40,"A":30,"B":101}[role]]*2
        if role == "B":
            assert not ledger and balances == [101]*3
            continue
        symbol = ledger[0]["key"][1]
        rows_for_symbol = tapes[symbol]
        price = next((m for m in rows_for_symbol if m["kind"]=="trade" and m["seq"]==6),None)
        bound = next((m for m in rows_for_symbol if m["kind"]=="mark" and m["through_ms"]==c.Q),None)
        sale = [x for x in ledger if x["action"]=="exit"]
        assert ledger[0]["action"] == "enter"
        if price and bound and bound["received_ms"]<=c.Q+5000:
            assert price["event_ms"] == c.Q-1 and price["received_ms"]==c.Q
            assert len(sale) == 1 and sale[0]["fee"] == 1
            assert sale[0]["key"] == ledger[0]["key"]
            assert sale[0]["at_ms"]==max(bound["received_ms"], permit)
            assert balances[-1]==balances[0]+price["price"]-1
        else:
            assert not sale and balances[-1]==balances[0] and account["net"] is None
        rows.append([role, permit-c.D, bound and bound["received_ms"]-c.D, balances])
    print(json.dumps([rows, d.content(b,r)]))


if __name__=="__main__":
    assert __debug__
    if len(sys.argv)>2:
        check(d.Episodes(sys.argv[2]),sys.argv[3])
    else:
        with TemporaryDirectory() as tmp:
            seen = []
            for kind in CASES:
                s = d.Episodes(Path(tmp)/kind)
                name = make(s,kind)
                cmd = [sys.executable,"-I","-B",__file__,sys.argv[1],str(s.home),name]
                rows, content = json.loads(subprocess.check_output(cmd))
                seen.append(content)
                print(kind, rows, "same as demo", content == seen[0], flush=True)
                for card in content[2][:2]:
                    print(card[0], [s for s in card[2] if any(t in s for t in
                          ("проводки", "Ждали", "порядок неизвестен", "Наблюдение",
                           "свежей цены", "не подтверждена", "Зачислено"))], flush=True)
            if len(sys.argv) == 2 and "Свободно до проводки" in str(seen[0]):
                assert len({json.dumps(screen, sort_keys=True) for screen in seen}) == len(CASES)
                for screen, expected in zip(seen, ("Ждали подтверждения цены",
                        "В окне выхода нет свежей цены", "Ждали подтверждения допуска",
                        "порядок неизвестен", "До +65000 мс включительно"), strict=True):
                    assert expected in str(screen[2][0][2])
                assert "Наблюдение 68" in str(seen[-1][2][0][2])
                assert "Зачислено" not in str(seen[-1][2])

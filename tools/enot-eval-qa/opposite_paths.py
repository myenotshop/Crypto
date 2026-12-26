"""Two opposite synthetic M1 paths. Run with a reviewed tools/enot-eval."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d
c = d.case


def read(home, name):
    s = d.Episodes(home)
    original = d.inventory(s.home)
    with patch.object(c, "_world", side_effect=AssertionError):
        pin, seal, b, r = s.read(name)
        assert seal and d.inventory(s.home) == original
    outcome = s.paths(name)[0]/"outcome"/"journal"/"trial"/"outcome.json"
    feeds = json.loads(outcome.read_bytes())["future"]["messages"]
    trades = [x for x in feeds.pop(c.A) if x["kind"] == "trade"][1:]
    assert all((t["event_ms"]-c.D, t["received_ms"]-c.D) == (n*10000-1,n*10000)
               for n,t in enumerate(trades, 1))
    target = next(t["received_ms"]-c.D for t in trades if t["price"] > 80)
    cancel = next(t["received_ms"]-c.D for t in trades if t["price"] < 40)
    accounts = r["single_case"]["values"]
    local = accounts["local"]
    assert [accounts[k]["net"] for k in c.ROLES] == [6,-7,0]
    assert local["fees"] == 2 and local["ledger"][-1]["at_ms"] == c.D+60500
    curve = local["valuation"]
    marks = curve["nodes"][1:7]
    assert all(n["cash"]==40 and n["marks"][0]["proof_ms"] == n["at_ms"]+500 for n in marks)
    assert [n["marks"][0]["kind"] for n in marks] == ["trade"]*5+["receivable"]
    assert marks[-1]["equity"]==107 and marks[-1]["marks"][0]["value"]==67
    common = [pin, b, feeds, accounts["A"], accounts["B"], local["ledger"]]
    return [d.digest(c.as_bytes(common)), target, cancel, [n["equity"] for n in marks],
            curve["drawdown"]["exact"], d.content(b,r), seal]


def compare(first, second, repeated):
    assert first[0]==second[0] and first[-1]!=second[-1]
    assert first[1:3]==[10000,20000] and second[1:3]==[30000,20000]
    assert [first[4],second[4]] == ([50,50] if repeated else [50,30])
    assert first[5][:2]==second[5][:2] and first[5][2][1:]==second[5][2][1:]
    for result in (first, second):
        print(result[1:5])
    print("same content", first[5]==second[5])
    if "Первая цена выше цели" in str(first[5]):
        assert first[5]!=second[5]
        assert "сначала выше цели" in str(first[5][2][0])
        assert "сначала ниже отмены" in str(second[5][2][0])


def exhaustive():
    """Five representative prices per sample. No ledger or simulated fills here."""
    rows = c._world("demo")["messages"][c.A]
    ticks = [r for r in rows if r["kind"] == "trade"][1:]
    counts = Counter()
    for path in product((35,40,60,80,85), repeat=6):
        for row, price in zip(ticks, path, strict=True):
            row["price"] = price
        lines = d._observed_prices(c.A, rows, c.D, 40, 80)
        low = path.index(35) if 35 in path else None
        high = path.index(85) if 85 in path else None
        order = [s for s in lines if s.startswith("Порядок")]
        if high is not None and low is not None:
            assert len(order) == 1
            expected = "сначала выше цели" if high < low else "сначала ниже отмены"
            assert expected in order[0]
            counts[expected] += 1
        else:
            assert not order
            counts["нет пары"] += 1
        if high is not None:
            i = lines.index("Первая цена выше цели · 85")
            assert f"+{10000*(high+1)-1} мс" in lines[i+1]
        if low is not None:
            title = "Первая цена строго ниже отмены · 35"
            i = lines.index(title if title in lines else "Цена 35")
            assert f"+{10000*(low+1)-1} мс" in lines[i+1]
    print(counts)


if __name__ == "__main__":
    assert __debug__
    if sys.argv[2:] == ["--exhaustive"]:
        exhaustive()
    elif len(sys.argv)>2:
        print(json.dumps(read(sys.argv[2],sys.argv[3])))
    else:
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = d.Episodes(folder/"plan")
            name = source.new()
            stamp = d.inventory(source.paths(name)[0]/"plan")
            for repeated in (True, False):
                saved = []
                for index, pair in enumerate(((85,55),(55,85))):
                    home = folder/f"{repeated}-{index}"
                    shutil.copytree(source.home, home)
                    s = d.Episodes(home)
                    world = c._world("demo")
                    prices = [60,pair[0],35,pair[1],35 if repeated else 55,64,68]
                    for m in world["messages"][c.A]:
                        if m["kind"]=="trade":
                            m["price"] = prices[m["seq"]]
                    with patch.object(c, "_world", return_value=world):
                        s.reveal(name)
                    assert stamp == d.inventory(s.paths(name)[0]/"plan")
                    cmd = [sys.executable, "-I", "-B", __file__, sys.argv[1], str(home), name]
                    a = subprocess.check_output(cmd)
                    assert a == subprocess.check_output(cmd)
                    saved.append(json.loads(a))
                compare(*saved, repeated)

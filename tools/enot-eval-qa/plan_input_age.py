"""Offline plan provenance, before disclosure. Pass tools/enot-eval as argument."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import case_desktop as d

c = d.case
TIMES = ("event_ms", "available_ms", "verified_ms")


def read(home, name):
    s = d.Episodes(home)
    before = d.inventory(s.home)
    with patch.object(c, "_world", side_effect=AssertionError), patch.object(
            c, "reveal", side_effect=AssertionError):
        pin, sealed, b, report = s.read(name)
        assert sealed is None and report is None
        cards, notes, results = d.content(b, report)
        assert not results and d.inventory(s.home) == before
    j = s.paths(name)[0]/"plan"/"journal"
    plan = json.loads((j/"trial"/"plan.json").read_bytes())
    msgs = json.loads((j/"minute").read_bytes())["messages"]
    data = []
    for sym, value, oi in ((c.A, 60, 900), (c.B, 70, 700)):
        last = next(r for r in msgs if r["kind"]=="trade" and r["seq"]==4 and r["symbol"]==sym)
        assert (last["event_ms"]-c.D, last["got_ms"]-c.D) == (-16500, -16470)
        assert last["source"] == "fixture-tape"
        inputs = next(r["inputs"] for r in b["snapshot"]["candidates"] if r["symbol"]==sym)
        candidate = next(r for r in plan["input"]["candidates"] if r["symbol"]==sym)
        q = candidate["confirmation"]
        answer = next(r for r in b["row"]["answers"] if r["actor"]=="local" and r["symbol"]==sym)
        source = plan["quote_evidence"][sym]["alternatives"][0]["quote"]
        assert source["source"] == "synthetic" and q["source"] == "replay-quote"
        assert all(q[k]==source[k] for k in TIMES)
        assert last["price"]==inputs["price"]["value"]==answer["trigger"]["level"]==q["value"]==value
        assert inputs["oi"]["value"]==oi
        stamps = [[c.D-row[t] for t in TIMES] for row in (inputs["price"], inputs["oi"], q)]
        data.append(stamps)
    timed = "input_notes" in b
    if timed:
        for card, stamps in zip(cards[:2], data, strict=True):
            price, oi, quote = stamps
            labels = card[3]
            assert any(f"Цена среза · возраст {price[0]} из 2000" in line for line in labels)
            assert any(f"OI · возраст {oi[0]} из 15000" in line for line in labels)
            assert any(f"Котировка входа {card[2][-1]} · возраст {quote[0]}" in line for line in labels)
        assert "Котировка" not in str(cards[2])
    return [pin, data, d.digest(c.as_bytes([cards, notes, results])), timed]


if __name__ == "__main__":
    assert __debug__
    if len(sys.argv)>2:
        print(json.dumps(read(sys.argv[2], sys.argv[3])))
    else:
        observe = c.fx.obs
        def shifted(value, event, *a, **k):
            result = observe(value, event, *a, **k)
            if event == c.T+100:
                result["event_ms"] = c.D-(1900 if value in (60,70) else 13500)
            return result

        with TemporaryDirectory() as tmp:
            store = d.Episodes(Path(tmp)/"profile")
            names = [store.new()]
            with patch.object(c.fx, "obs", shifted):
                names.append(store.new())
            runs = []
            for name, p, oi in zip(names, (1400,1900), (1400,13500), strict=True):
                saved = read(store.home, name)
                cmd = [sys.executable, "-I", "-B", __file__, sys.argv[1], str(store.home), name]
                assert saved == json.loads(subprocess.check_output(cmd))
                pin, fields, view, timed = saved
                assert fields == [[[p,1280,1100], [oi,1280,1100], [400,280,100]]]*2
                runs.append(saved)
                print("plan",pin[:12],"ages",fields[0],"content",view[:12])
            assert runs[0][0] != runs[1][0]
            print("same content", runs[0][2]==runs[1][2])
            if timed:
                assert runs[0][2] != runs[1][2]

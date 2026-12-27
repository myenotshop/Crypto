"""Check the synthetic replay only. No broker or market feed."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case


def kinds(obj):
    if isinstance(obj, dict):
        if "kind" in obj:
            yield obj["kind"]
        for v in obj.values():
            yield from kinds(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from kinds(v)
    elif isinstance(obj, str) and obj.startswith(("{", "[")):
        try:
            nested = json.loads(obj)
        except ValueError:
            return
        yield from kinds(nested)


def one(root, mode, price, baseline):
    s = d.Episodes(root)
    prepare = c.prepare
    with patch.object(c, "prepare", lambda path: prepare(path, mode)):
        name = s.new()
    world = c._world("demo")
    trades = [t for t in world["messages"][c.A] if t["kind"] == "trade"]
    assert trades[3]["received_ms"] == c.D + 30000
    trades[3]["price"] = price
    with patch.object(c, "_world", return_value=world):
        s.reveal(name)
    stamp = d.inventory(root)
    with patch.object(c, "_world", side_effect=AssertionError):
        _, _, before, report = d.Episodes(root).read(name)
    assert stamp == d.inventory(root)
    folder = s.paths(name)[0]
    stage = folder/"outcome"
    journal = stage/"journal"
    replies = json.loads((journal/"trial"/"local.json").read_bytes())["body"]
    row, = [r["row"] for r in replies["cards"] if r["row"]["symbol"] == c.A]
    assert row["cancel"]["level"] == 40
    events = set()
    files = 0
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix in (".svg", ".html"):
            continue
        files += 1
        for line in p.read_bytes().splitlines():
            try:
                obj = json.loads(line)
            except (ValueError, UnicodeError):
                continue
            events.update(kinds(obj))
    expected = {"card", "count", "mark", "reveal", "roster", "snapshot", "trade"}
    if mode == "held":
        expected.add("stop_exit")
    print(mode, price, files, sorted(events))
    assert events == expected
    accounts = report["single_case"]["values"]
    a = accounts["local"]
    ledger = a["ledger"]
    assert ledger[0]["action"] == "enter" and ledger[0]["key"] == (c.SID, c.A)
    assert ledger[0]["locked"] == 60 and ledger[0]["at_ms"] == c.D
    if mode == "held":
        assert a["state"] == "withheld" and a["net"] is None
        assert not any(r["action"] == "exit" for r in ledger)
    else:
        assert a["state"] == "closed" and a["net"] == 6
        assert ledger[-1]["action"] == "exit" and ledger[-1]["at_ms"] == c.D + 60500
    assert accounts["B"]["state"] == "pass" and not accounts["B"]["ledger"]
    _, notes, cards = d.content(before, report)
    print(a["state"], a["net"], [t for t in cards[0][2] if "допуск" in t.lower()
                                or "запрет" in t.lower() or "Минимум" in t])
    for ext in ("html", "svg"):
        before_text = (stage/"screen"/("before."+ext)).read_text(encoding="utf8")
        after_text = (stage/"screen"/("after."+ext)).read_text(encoding="utf8")
        assert before_text == (folder/"plan"/"screen"/("before."+ext)).read_text(encoding="utf8")
        for text in (before_text, " ".join(notes)):
            assert ("Защитное действие не моделируется" in text) == (not baseline)
        for text in (after_text, str(cards)):
            assert text.count("Защита не подтверждена") == (0 if baseline else 2)
            assert text.count("Защита не требуется") == (0 if baseline else 1)
    return {k:v["ledger"] for k,v in accounts.items()}


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    with TemporaryDirectory() as tmp:
        for mode in ("normal", "held"):
            control, changed = [one(Path(tmp)/(mode+str(p)), mode, p, "--baseline" in sys.argv)
                                for p in (56, 35)]
            assert control == changed


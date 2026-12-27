"""Offline. python -I -B incomplete_minute.py tools/enot-eval [--baseline]."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

c = d.case
baseline = "--baseline" in sys.argv


def sample(root, mode):
    store = d.Episodes(root)
    original, select = c.trade, c.volume_scan.select

    def deliver(*args, **kw):
        row = original(*args, **kw)
        if mode in ("edge", "late") and row["symbol"] == c.C and row["seq"] == 4:
            row["got_ms"] = c.M.at_ms + int(mode == "late")
        return row

    def feed(rule, sid, at, roster, rows):
        if mode == "absent":
            rows = [r for r in rows if not (r["symbol"] == c.C and r.get("seq") == 4)]
        return select(rule, sid, at, roster, rows)

    valid = mode in ("control", "edge")
    with patch.object(c, "trade", deliver), patch.object(c.volume_scan, "select", feed):
        expected = d._fixture_minute()
        scores = expected["measured"]
        assert [scores[s]["value"] for s in (c.A, c.B)] == [230, 287]
        assert (c.C in expected["rejected"]) == valid
        if valid:
            assert scores[c.C]["value"] == 98
        else:
            assert scores[c.C] == {"status": "no_data", "reason": "missing_trades"}
        with patch.object(c, "prepare", wraps=c.prepare) as prepare:
            try:
                name = store.new()
            except ValueError as exc:
                assert not valid
                name, = store.names()
                if baseline:
                    assert str(exc) == "Unresolved selection"
                else:
                    assert isinstance(exc, d.MinuteUnresolved) and exc.name == name
            else:
                assert valid
            assert prepare.call_count == int(valid or baseline)
    raw = expected["proof"]
    assert d._select_minute(json.loads(raw)["messages"])["proof"] == raw
    folder, anchors = store.paths(name)
    stamp = d.inventory(root)
    store = d.Episodes(root)
    status, text = d._episode_status(store, name)
    if valid:
        assert status == "plan" and store.read(name)[1] is None
    elif baseline:
        assert status == "failed" and "неполная запись" in text
        assert not any(p.is_file() for p in root.rglob("*"))
    else:
        assert status == "none" and c.C in text and "Не хватает сделок" in text
        assert {p.name for p in anchors.iterdir()} == {d.UNRESOLVED}
        assert (folder/"plan"/"journal"/"minute").read_bytes() == raw
        assert not (folder/"outcome").exists()
        for call in (store.read, store.reveal):
            try:
                call(name)
            except d.MinuteUnresolved as exc:
                assert exc.reasons == {c.C: "missing_trades"}
            else:
                raise AssertionError("Incomplete minute permitted")
    assert stamp == d.inventory(root)
    print(mode, status, text)
    return raw


def interruption(root):
    store = d.Episodes(root)
    with patch.object(c, "prepare", side_effect=OSError("interrupted")):
        try:
            store.new()
        except OSError:
            pass
        else:
            raise AssertionError
    name, = store.names()
    assert not any(p.is_file() for p in root.rglob("*"))
    assert d._episode_status(store, name)[0] == "failed"


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch.object(c, "_world", side_effect=AssertionError) as future:
        outputs = [sample(Path(tmp)/v, v) for v in ("control", "edge", "late", "absent")]
        assert outputs[2] == outputs[3] and len(set(outputs)) == 3
        interruption(Path(tmp)/"interruption")
        future.assert_not_called()

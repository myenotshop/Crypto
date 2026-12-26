"""Offline integration check with separately pinned BRAIN modules on sys.path."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from journal import Journal, load, LIMITS
from test_capital import T, example
from capital import compare


def check():
    batches, exits = example()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        clock = [T-1000]
        j = Journal(root/"journal.db", clock=lambda: clock[0])
        try:
            j.add(dict(id="s:roster", kind="roster", session="s", mode="fixture",
                       at_ms=clock[0], source="synthetic", symbols=["TEST-A", "TEST-B"]))
            for b in batches:
                clock[0] = b.snapshot["at_ms"]
                j.add(b.snapshot)
            head = j.export(root/"snapshot.jsonl")
        finally:
            j.close()

        def from_export():
            rows = load(root/"snapshot.jsonl", head)
            snaps = {r["id"]: r for r in rows if r["kind"] == "snapshot"}
            limits = LIMITS["scalp"]
            return [replace(b, snapshot=snaps[b.snapshot["id"]],
                            price_limit_ms=limits["price"], oi_limit_ms=limits["oi"])
                    for b in batches]

        result = compare(10010, from_export(), exits)
        assert result == compare(10010, batches, exits)
        assert result["status"] == "order_sensitive"
        assert result["entry_first"]["net"] == 0
        assert result["exit_first"]["net"] == -70
        # A modified in-memory copy must not change the next replay from disk.
        modified = from_export()
        modified[0].snapshot["candidates"][1]["inputs"]["price"]["value"] = 777
        assert compare(10010, modified, exits) != result
        assert compare(10010, from_export(), exits) == result
        print(head, result["status"], "entry_first=0 exit_first=-70")


if __name__ == "__main__":
    check()

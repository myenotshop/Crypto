"""Read a synthetic plan in a fresh process. No disclosure or market data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import subprocess
import sys

module = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(module))
import case_desktop as d


def stamp(root):
    return d.inventory(root), {p: p.stat().st_mtime_ns for p in root.rglob("*")}


def inspect(root, baseline):
    s = d.Episodes(root)
    name, = s.names()
    with patch.object(d.case, "_world", side_effect=AssertionError) as future:
        _, result, before, report = s.read(name)
        cards, notes, outcomes = d.content(before, report)
        future.assert_not_called()
    assert result is None and report is None and not outcomes
    screen = s.paths(name)[0]/"plan"/"screen"
    outputs = [str((cards, notes))] + [
        (screen/("before."+ext)).read_text(encoding="utf8") for ext in ("html", "svg")]
    assert d.case.linked.INITIAL == 101 and d.case.linked.FEE == 1
    for symbol, entry in ((d.case.A, 60), (d.case.B, 70)):
        row, = [x for x in before["snapshot"]["candidates"] if x["symbol"] == symbol]
        assert row["inputs"]["price"]["value"] == entry
        cash = 101 - entry - 1
        threshold = 101 - cash + 1
        path = [cash + price - 1 - 101 for price in range(threshold-1, threshold+2)]
        assert path == [-1, 0, 1]
        label = f"Выход в ноль {threshold} (+2)"
        for view in outputs:
            assert symbol in view and str(entry) in view
            assert (label in view) == (not baseline)
        print(symbol, cash, threshold, path)
    assert all("Выход в ноль" not in str(card) for card in cards if card[0] == d.case.C)
    assert not (s.paths(name)[0]/"outcome").exists()


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    if "--read" in sys.argv:
        inspect(Path(sys.argv[-1]), "--baseline" in sys.argv)
    else:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"profile"
            with patch.object(d.case, "_world", side_effect=AssertionError) as future:
                d.Episodes(root).new()
                future.assert_not_called()
            original = stamp(root)
            subprocess.run([sys.executable, "-I", "-B", *sys.argv, "--read", str(root)], check=True)
            assert stamp(root) == original
            print(len(original[1]), "entries unchanged")


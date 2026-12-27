"""Compare synthetic pre-disclosure views. No requests for the outcome."""
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d

VARIANTS = ("normal", "held", "held-b", "late-entry", "unconfirmed")


def sample(directory, variant, fixed):
    store = d.Episodes(directory)
    prepare = d.case.prepare
    with ExitStack() as stack:
        if fixed:
            stack.enter_context(patch.object(d.case.trial.time, "time_ns", return_value=1700000000000000000))
        stack.enter_context(patch.object(d.case, "prepare", lambda root: prepare(root, variant)))
        name = store.new()
    stamp = d.inventory(store.home)
    pin, result, before, report = store.read(name)
    assert result is None and report is None
    window = d.Window.__new__(d.Window)
    window.tk, window.body, window.label, window.canvas = Mock(), Mock(), Mock(), Mock()
    with patch("tkinter.font.Font") as font:
        font.return_value.metrics.return_value = 18
        font.return_value.measure.return_value = 32
        window.draw(pin, result, before, report, name=name)
    labels = [call.args[1].replace(name, "<episode>") for call in window.label.call_args_list]
    screen = store.paths(name)[0] / "plan" / "screen"
    pages = [(screen / ("before." + ext)).read_text(encoding="utf-8") for ext in ("html", "svg")]
    assert d.inventory(store.home) == stamp
    visible = [pin[:12] in view for view in [str(labels), *pages]]
    assert visible == [("--baseline" in sys.argv)] * 3
    return [json.dumps(labels), *pages, json.dumps(d.content(before, report), sort_keys=True)]


def collect(out, fixed, reverse):
    with patch.object(d.case, "reveal", side_effect=AssertionError) as reveal, \
            patch.object(d.case, "_world", side_effect=AssertionError) as future:
        order = list(VARIANTS)
        if reverse:
            order.reverse()
        rows = {v: sample(out.parent / (out.name + v), v, fixed) for v in order}
        reveal.assert_not_called()
        future.assert_not_called()
    out.write_text(json.dumps(rows), encoding="utf-8")


def compare(root, fixed):
    groups = []
    for i in range(2):
        output = root / f"run-{fixed}-{i}"
        subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1], "--child",
                        output, str(fixed), str(i), *sys.argv[2:]], check=True)
        groups.append(json.loads(output.read_text(encoding="utf-8")))
    counts = [len({row[i] for group in groups for row in group.values()}) for i in range(4)]
    repeats = [sum(groups[0][v][i] == groups[1][v][i] for v in VARIANTS) for i in range(4)]
    print("fixed", fixed, "distinct", counts, "same on repeat", repeats, flush=True)
    assert counts[3] == 1
    if "--baseline" not in sys.argv:
        assert counts == [1]*4
    elif fixed:
        assert counts[:3] == [5]*3 and repeats[:3] == [5]*3


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Assertions required")
    if sys.argv[2:3] == ["--child"]:
        collect(Path(sys.argv[3]), sys.argv[4] == "True", sys.argv[5] == "1")
    else:
        with TemporaryDirectory() as folder:
            for fixed in (False, True):
                compare(Path(folder), fixed)

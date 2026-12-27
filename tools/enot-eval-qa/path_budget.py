"""Linux regression: python3 -I -B path_budget.py tools/enot-eval [--baseline].

Uses real kernel pathname failures, exclusively in a temporary directory.
"""
import errno
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d


def deep(root, k):
    path = root / ("test-" + str(k))
    left = os.pathconf(root, "PC_PATH_MAX") - 2 - k - len(os.fsencode(path))
    assert 0 < left < 65536
    while left:
        step = min(190, left)
        if left - step == 1:
            step -= 1
        assert step >= 2
        path /= "x" * (step - 1)
        left -= step
    path.mkdir(parents=True)
    return path


def recheck(path, state):
    store = d.Episodes(path)
    name, = store.names()
    stamp = d.inventory(path)
    with patch.object(d.case, "_world", side_effect=AssertionError) as future:
        if state == "incomplete":
            for action in (store.read, store.reveal):
                try:
                    action(name)
                except d.IncompleteSave:
                    continue
                raise AssertionError("missing lock")
        else:
            assert bool(store.read(name)[1]) == (state == "done")
        future.assert_not_called()
    assert d.inventory(path) == stamp


def exercise(root, old):
    source = d.Episodes(root / "короткий")
    name = source.new()
    plan = source.read(name)
    for k in range(121, 128):
        home = deep(root, k)
        store = d.Episodes(home)
        if old or k == 127:
            episode = store.new()
            assert store.read(episode)[1] is None
        else:
            try:
                store.new()
            except d.StorageProbeFailed as exc:
                assert exc.__cause__.errno == errno.ENAMETOOLONG
            else:
                raise AssertionError("new yielded an unusable plan")
            assert not list(home.iterdir())
            shutil.copytree(source.home, home, dirs_exist_ok=True)
            episode = name
            assert store.read(name) == plan
        stamp = d.inventory(home)
        with patch.object(d.case, "_world", wraps=d.case._world) as future:
            try:
                result = store.reveal(episode)
            except OSError as exc:
                assert k < 127
                if old:
                    if k < 124:
                        assert isinstance(exc, shutil.Error) and ".capture" in str(exc)
                    else:
                        assert exc.errno == errno.ENAMETOOLONG and exc.filename.endswith("/complete")
                    state = "incomplete"
                else:
                    assert isinstance(exc, d.StorageProbeFailed)
                    assert exc.__cause__.errno == errno.ENAMETOOLONG
                    assert d.inventory(home) == stamp
                    state = "plan"
            else:
                assert k == 127 and result
                state = "done"
            assert future.call_count == int(k == 127 or (old and k >= 124))
            print(k, state, future.call_count, flush=True)
        subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1],
                        "--read", str(home), state], check=True)
        if state == "plan" and k == 126:
            short = d.Episodes(root / "перенос")
            shutil.copytree(home, short.home)
            assert short.read(name) == plan
            result = short.reveal(name, expected_pin=plan[0])
            assert short.read(name)[1] == result


if __name__ == "__main__":
    if not __debug__ or not sys.platform.startswith("linux"):
        sys.exit("Use Linux with assertions enabled")
    if sys.argv[2:3] == ["--read"]:
        recheck(Path(sys.argv[3]), sys.argv[4])
    else:
        with TemporaryDirectory() as tmp:
            exercise(Path(tmp), "--baseline" in sys.argv)

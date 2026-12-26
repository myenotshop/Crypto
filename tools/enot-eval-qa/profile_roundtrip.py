"""Run with python3 -I -B profile_roundtrip.py path/to/tools/enot-eval [--baseline]."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import case_desktop as d


def files(root):
    return {p.relative_to(root): d.digest(p.read_bytes())
            for p in root.rglob("*") if p.is_file()}


def check(root, names, baseline):
    source = d.Episodes(root / "источник")
    plan, done, *lost = names
    expected = files(source.home)
    for label in ("всё", "файлы"):
        copy = d.Episodes(root / label)
        assert set(copy.names()) == set(names)
        assert files(copy.home) == expected
        for name in (plan, done):
            assert source.read(name) == copy.read(name)
        assert copy.read(plan)[1] is None and copy.read(done)[1]
        states = []
        for name in lost:
            try:
                copy.read(name)
            except ValueError:
                states.append("blocked")
            else:
                states.append("plan")
        assert files(copy.home) == expected
        counts = []
        for name in [done, *lost]:
            with patch.object(d.case, "reveal", side_effect=InterruptedError) as spy:
                try:
                    copy.reveal(name)
                except (ValueError, InterruptedError):
                    pass
                else:
                    raise AssertionError("unexpected result")
                counts.append(spy.call_count)
        print(label, len(expected), states, counts)
        gap = baseline and label == "файлы"
        assert states == (["plan"] * 3 + ["blocked", "plan"] if gap else ["blocked"] * 5)
        assert counts == ([0, 1, 1, 1, 0, 1] if gap else [0] * 6)


def generate(root):
    store = d.Episodes(root / "источник")
    names = [store.new() for _ in range(7)]
    store.reveal(names[1])
    mkdir = os.mkdir
    for name, stop in zip(names[2:], ["claim", "stage", "journal", "provider", "lost"]):
        stage = store.paths(name)[0] / "outcome"
        halt = {"claim": store.disclosures / name, "stage": stage, "journal": stage / "journal"}.get(stop)

        def intercept(path, *args, **kwargs):
            mkdir(path, *args, **kwargs)
            if Path(path) == halt:
                raise InterruptedError

        original = d.case.reveal

        def provider(*args):
            if stop == "lost":
                assert original(*args)
            raise InterruptedError

        with patch.object(os, "mkdir", intercept), patch.object(d.case, "reveal", side_effect=provider) as spy:
            try:
                store.reveal(name)
            except InterruptedError:
                pass
            else:
                raise AssertionError("missed interruption")
            assert spy.call_count == int(stop in ("provider", "lost"))
        if stop == "lost":
            shutil.rmtree(stage)
        try:
            store.read(name)
        except ValueError:
            pass
        else:
            raise AssertionError("source reopened")
    shutil.copytree(store.home, root / "всё")
    for rel in files(store.home):
        target = root / "файлы" / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(store.home / rel, target)
    return names


if __name__ == "__main__":
    if sys.argv[2:3] == ["--read"]:
        check(Path(sys.argv[3]), sys.argv[4:11], "--baseline" in sys.argv)
    else:
        with TemporaryDirectory() as directory:
            episodes = generate(Path(directory))
            subprocess.run([sys.executable, "-I", "-B", __file__, sys.argv[1],
                            "--read", directory, *episodes, *sys.argv[2:]], check=True)

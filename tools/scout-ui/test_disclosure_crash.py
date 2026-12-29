"""Real writer, synthetic case. Stop disposable children at publication boundaries."""
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import test_disclosure_history as base

app = base.app

CHILD = r"""
import os, sys, shutil
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
from disclosure_history import app
root, name, stop = sys.argv[2:]
store = app.Episodes(Path(root))
folder, anchors = store.paths(name)
claim = store.disclosures / name
stage = folder / 'outcome'
link, mkdir, copy, reveal = os.link, Path.mkdir, shutil.copy2, app.case.reveal
def reached(point):
    if point == stop:
        os._exit(73)
def linked(src, dst, *a, **kw):
    result = link(src, dst, *a, **kw)
    for path, point in ((anchors / app.START, 'start'), (anchors / 'outcome', 'receipt'),
                        (claim / 'complete', 'complete')):
        if Path(dst) == path:
            reached(point)
    return result
def created(path, *a, **kw):
    result = mkdir(path, *a, **kw)
    if path == claim:
        reached('claim')
    if path == stage:
        reached('stage')
    return result
def copied(src, dst, *a, **kw):
    result = copy(src, dst, *a, **kw)
    if Path(dst).is_relative_to(stage):
        reached('fragment')
    return result
tree = shutil.copytree
def copying(src, dst, *a, **kw):
    if Path(dst) == stage / 'journal':
        kw['copy_function'] = copied
    return tree(src, dst, *a, **kw)
def simulated(*a, **kw):
    reached('before')
    result = reveal(*a, **kw)
    reached('after')
    return result
with patch.object(os, 'link', linked), patch.object(Path, 'mkdir', created), \
     patch.object(shutil, 'copytree', copying), patch.object(app.case, 'reveal', simulated):
    store.reveal(name)
"""


class Crash(base.Copies):
    def test_restart(self):
        # Identical starting bytes and retained digests for every stop.
        seen = {}
        for stop, label in (("start", "только started"), ("claim", "started и папка"),
                            ("stage", "без итоговой"), ("fragment", "без итоговой"),
                            ("before", "без итоговой"), ("after", "без итоговой"),
                            ("receipt", "имя итоговой"), ("complete", "имя итоговой")):
            with self.subTest(stop=stop):
                root = self.x.x.top / stop
                shutil.copytree(self.store.home, root)
                here = Path(__file__).resolve().parent
                proc = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD,
                                       here, root, self.name, stop],
                                      capture_output=True, text=True, timeout=45)
                self.assertEqual(proc.returncode, 73, proc.stderr)
                store = app.Episodes(root)
                self.assertEqual(store._claim(self.name) is None, stop == "start")
                before = app.inventory(root)
                args = root, *self.args[1:]
                text = self.verify(args=args)
                self.assertIn(label, text)
                seen[stop] = text
                self.assertEqual(base.fixture.check.inspect(*args)[0], 2)
                self.assertEqual(base.demo.flow.inspect(root, self.name, args[3])[0], 0)
                with patch.object(app.case, "reveal", side_effect=AssertionError):
                    if stop == "complete":
                        self.assertIsNotNone(store.read(self.name)[1])
                    else:
                        with self.assertRaises((ValueError, app.IncompleteSave)):
                            store.read(self.name)
                    with self.assertRaises((ValueError, app.IncompleteSave)):
                        store.reveal(self.name)
                self.assertEqual(app.inventory(root), before)
        self.assertEqual(len(set(seen.values())), 4)
        self.assertEqual(seen["before"], seen["after"])
        self.assertEqual(seen["receipt"], seen["complete"])

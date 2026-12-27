"""Use fresh folders, fake dialogs and real generated files."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from release import FILES, PREFIX, ROOT, package, payload, validate


class Release(unittest.TestCase):
    def test_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in FILES:
                shutil.copyfile(ROOT/name, root/name)
            for stray in ("journal.json", "notes.txt", "secret.mp4", "other.py", "private.srt"):
                (root/stray).write_bytes(b"test-only")
            archive = root/"pilot.zip"
            self.assertEqual(package(archive, root), package(root/"again.zip"))
            with self.assertRaises(FileExistsError):
                package(archive, root)
            with ZipFile(archive, "a") as z:
                z.writestr(PREFIX+"journal.json", b"test-only")
            with self.assertRaises(ValueError):
                validate(archive, payload(root))
            (root/"review.html").unlink()
            with self.assertRaises(ValueError):
                package(root/"missing.zip", root)

    def test_documented_files(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp)/"pilot.zip"
            package(archive)
            with ZipFile(archive) as z:
                folder = PREFIX
                docs = [z.read(folder+name).decode("utf8") for name in ("README.md", "START.txt")]
                for doc in docs:
                    self.assertIn("Видеолаборатория 0.4-rc3", doc.splitlines()[0])
                required = {"action.html", "action.py", "compare.html", "review.html"}
                required.update(re.findall(r"\b[\w-]+\.(?:cmd|py|html)\b", " ".join(docs)))
                for name in required - {"index.html", "start.html"}:
                    self.assertIn(folder+name, z.namelist())

    def test_clean(self):
        with tempfile.TemporaryDirectory(prefix="Проба 100% & ") as folder:
            root = Path(folder)
            archive = root/"pilot.zip"
            package(archive)
            with ZipFile(archive) as z:
                self.assertEqual(z.namelist(), [PREFIX+n for n in FILES]+[PREFIX+"SHA256SUMS.txt"])
                z.extractall(root)
            unpacked = root/PREFIX
            self.assertEqual(payload(unpacked), payload(ROOT))
            for name in ("Own.cmd", "Verify.cmd", "Pilot.cmd"):
                raw = (unpacked/name).read_bytes()
                self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))
            # Separate interpreter. Only the extracted folder is added to the search path.
            result = subprocess.run([sys.executable, "-I", "-B", "-c", CHECK],
                                    cwd=unpacked, check=True, timeout=120,
                                    capture_output=True, encoding="utf8")
            self.assertIn("A+B OK", result.stdout)
            self.assertEqual(set(p.name for p in unpacked.iterdir()), set(FILES) | {"SHA256SUMS.txt"})


CHECK = """
import sys
from pathlib import Path
from unittest.mock import Mock
sys.path.insert(0,str(Path.cwd()))
from action import export, verify_action
from own import run, Cancelled
from pilot import fixture
from reopen import reopen
from media import IntakeError
from verify import verify
root=Path.cwd().parent
movie=fixture(root,'reference.mp4')
other=fixture(root,'edge.webm')
ui=Mock()
ui.file.return_value=movie
ui.choice.return_value='none'
ui.confirm.return_value=True
launch=Mock()
a=run(ui,root,launch)
launch.assert_called_once_with(str(a))
ready=a.parents[1]
verify(ready,movie)
def check(side,source=movie,error=None):
    ui.file.side_effect=[ready/'receipt.json',source]
    ui.choice.return_value=side
    launch.reset_mock()
    try:
        result=reopen(ui,launch)
    except (Cancelled,IntakeError) as exc:
        if error is None or not isinstance(exc,error):
            raise
        launch.assert_not_called()
    else:
        if error or result!=ready/side/'index.html':
            raise AssertionError('incorrect side or missing rejection')
        launch.assert_called_once_with(str(result))
check('A')
check('B')
ui.confirm.return_value=False
check('A',error=Cancelled)
ui.confirm.return_value=True
check(None,error=Cancelled)
check('A',other,IntakeError)
(ready/'B'/'index.html').write_bytes(b'test')
check('A',error=IntakeError)
print('A+B OK')
"""

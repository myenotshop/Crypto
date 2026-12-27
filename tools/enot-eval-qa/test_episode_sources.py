"""Run python3 -I -B test_episode_sources.py beside the two source trees."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_episode_sources as check


class Sources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.source = self.work / "source"
        for folder in check.REQUIRED:
            root = self.source / folder
            root.mkdir(parents=True)
            for path in (HERE.parent / folder).glob("*.py"):
                shutil.copyfile(path, root / path.name)
        self.count = check.verify(self.source)

    def test_extracted_modules(self):
        target = self.work / "распаковано"
        for folder, names in check.REQUIRED.items():
            (target / folder).mkdir(parents=True)
            for name in names.split():
                path = self.source / folder / (name + ".py")
                shutil.copyfile(path, target / folder / path.name)
        self.assertEqual(check.verify(target, self.source), 35)
        with self.assertRaisesRegex(ValueError, "independent"):
            check.verify(target, target)
        for rel in ("enot-eval/linked.py", "brain02/journal.py"):
            module = target / rel
            clean = module.read_bytes()
            for change, reason in ((b"\r\n", "CR in source"), (b"\r", "CR in source"),
                                   (b"# extra\n", "differs")):
                module.write_bytes(clean + change)
                with self.assertRaisesRegex(ValueError, reason):
                    check.verify(target, self.source)
                self.assertEqual(module.read_bytes(), clean + change)
            module.unlink()
            with self.assertRaisesRegex(ValueError, "missing"):
                check.verify(target, self.source)
            module.write_bytes(clean)
        extra = target / "brain02" / "extra.py"
        extra.write_bytes(b"# extra\r\n")
        with self.assertRaisesRegex(ValueError, "CR in source"):
            check.verify(target)
        extra.write_bytes(b"# extra\n")
        with self.assertRaisesRegex(ValueError, "missing"):
            check.verify(target, self.source)

    def test_checkout_and_archive(self):
        env = {k: os.environ[k] for k in ("PATH", "SystemRoot") if k in os.environ}
        env.update(HOME=str(self.work), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

        def git(root, *args):
            subprocess.run(["git", "-c", "user.name=Offline", "-c", "user.email=test@localhost",
                            *args], cwd=root, env=env, check=True, capture_output=True)

        git(self.source, "init", "-q")
        git(self.source, "add", ".")
        git(self.source, "commit", "-qm", "baseline")
        old = self.work / "old"
        git(self.work, "clone", "-qc", "core.autocrlf=true", str(self.source), str(old))
        with self.assertRaisesRegex(ValueError, "CR in source"):
            check.verify(old)
        for folder in check.REQUIRED:
            attr = Path(folder) / ".gitattributes"
            shutil.copyfile(HERE.parent / attr, self.source / attr)
        git(self.source, "add", ".")
        git(self.source, "commit", "-qm", "source EOL")
        git(old, "pull", "--ff-only")
        # Updating attributes alone need not rewrite existing worktrees.
        stale = sum(b"\r" in p.read_bytes() for p in old.glob("*/*.py"))
        print("Existing checkout with CR after pull:", stale)
        if stale:
            with self.assertRaisesRegex(ValueError, "CR in source"):
                check.verify(old)
        for mode in ("true", "false", "input"):
            target = self.work / mode
            git(self.work, "clone", "-qc", "core.autocrlf=" + mode, str(self.source), str(target))
            self.assertEqual(check.verify(target, self.source), self.count)
        archive = self.work / "files.zip"
        git(self.source, "-c", "core.autocrlf=true", "archive", "--format=zip", "-o", str(archive), "HEAD")
        with zipfile.ZipFile(archive) as files:
            modules = [name for name in files.namelist() if name.endswith(".py")]
            self.assertEqual(len(modules), self.count)
            for name in modules:
                self.assertEqual(files.read(name), (self.source / name).read_bytes())


if __name__ == "__main__":
    unittest.main()

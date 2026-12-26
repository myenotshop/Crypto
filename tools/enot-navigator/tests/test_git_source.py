"""Local file:// Git servers only. No GitHub account or network required."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from live import git_source


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, timeout=15).stdout.decode().strip()


@unittest.skipUnless(shutil.which("git"), "Git is not installed")
class GitSourceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.remote = self.root / "source with spaces"
        self.remote.mkdir()
        for change in (patch.object(git_source, "_REMOTE", self.remote.as_uri()),
                       patch.dict(os.environ, {"HOME": tmp.name})):
            change.start()
            self.addCleanup(change.stop)
        git(self.remote, "init", "--initial-branch=main", "--template=")
        git(self.remote, "config", "uploadpack.allowFilter", "true")
        git(self.remote, "config", "uploadpack.allowAnySHA1InWant", "true")
        git(self.remote, "config", "user.name", "Fixture")
        git(self.remote, "config", "user.email", "fixture@example.invalid")
        (self.remote / "old").write_bytes(b"old version")
        self.old = self.commit()
        self.name = "карты/Вход [1].md"
        (self.remote / "карты").mkdir()
        (self.remote / self.name).write_bytes("Привіт!\n".encode("utf-8-sig"))
        (self.remote / "карты/Вход 1.md").write_bytes(b"not requested")
        (self.remote / "file").write_bytes(b"hello\n")
        (self.remote / "binary").write_bytes(b"\xff")
        self.main = self.commit()
        self.cache = self.root / "cache"
        self.source = git_source.GitSource(self.cache)

    def commit(self):
        git(self.remote, "add", ".")
        git(self.remote, "commit", "-m", "fixture")
        return git(self.remote, "rev-parse", "HEAD")

    def objects(self):
        rows = git(self.source._repo, "cat-file", "--batch-all-objects", "--batch-check")
        return {oid: kind for oid, kind, _ in (row.split() for row in rows.splitlines())}

    def test_shallow_fetch_exact_paths_only(self):
        self.assertEqual(self.source.probe(), (self.main, []))
        self.assertEqual(self.objects(), {})
        files = self.source.read(self.main, ["missing", self.name, "file", "file"])
        self.assertEqual(files, {self.name: "Привіт!\n", "file": "hello\n"})
        objects = self.objects()
        self.assertNotIn(self.old, objects)
        self.assertEqual({oid for oid, typ in objects.items() if typ == "blob"},
                         {git(self.remote, "rev-parse", "HEAD:" + name) for name in files})
        self.assertEqual(git(self.source._repo, "rev-parse", "--is-bare-repository"), "true")
        self.assertFalse((self.source._repo / "file").exists())
        self.assertEqual(git(self.remote, "status", "--porcelain"), "")

    def test_pin_and_refresh_same_cache(self):
        sha, _ = self.source.probe()
        (self.remote / "file").write_bytes(b"new")
        updated = self.commit()
        self.assertEqual(self.source.read(sha, ["file"]), {"file": "hello\n"})
        other = git_source.GitSource(self.cache)
        self.assertEqual(other.probe()[0], updated)
        self.assertEqual(other.read(updated, ["file"]), {"file": "new"})
        with self.assertRaisesRegex(RuntimeError, "^git_format$"):
            other.read(sha, ["file"])

    def test_unsupported_filter_stops_before_fetch(self):
        git(self.remote, "config", "uploadpack.allowFilter", "false")
        with self.assertRaisesRegex(RuntimeError, "^git_format$"):
            self.source.probe()
        self.assertEqual(self.objects(), {})

    def test_refuse_other_repositories(self):
        collision = self.root / "unrelated" / self.source._repo.name
        collision.mkdir(parents=True)
        git(collision, "init", "--bare", "--template=")
        before = (collision / "config").read_bytes()
        with self.assertRaisesRegex(RuntimeError, "^git_format$"):
            git_source.GitSource(collision.parent)
        self.assertEqual((collision / "config").read_bytes(), before)

    def test_ignore_ambient_git_directory_and_reject_bad_inputs(self):
        with patch.dict(os.environ, {"GIT_DIR": str(self.remote / ".git")}):
            sha, _ = self.source.probe()
            for path in ("../old", "/x", "a:b", "x\nfile", "."):
                with self.assertRaisesRegex(RuntimeError, "^git_format$"):
                    self.source.read(sha, [path])
            self.assertEqual(self.source.read(sha, ["карты", "*"]), {})
        self.assertNotIn("blob", self.objects().values())
        with self.assertRaisesRegex(RuntimeError, "^git_format$"):
            self.source.read(sha, ["binary"])

    def test_timeout_and_missing_executable_do_not_leak_details(self):
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("private", 45)):
            with self.assertRaisesRegex(RuntimeError, "^git_access$"):
                self.source.probe()
        with patch("shutil.which", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "^git_missing$"):
                git_source.GitSource(self.cache)

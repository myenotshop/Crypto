"""Synthetic PR refs in a local Git repository. Never contact GitHub."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from live import git_source
from live.git_signals import git_signals


@unittest.skipUnless(shutil.which("git"), "Git is not installed")
class GitSignalsTests(unittest.TestCase):
    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.remote, capture_output=True,
                              check=True, timeout=15).stdout.decode().strip()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.remote = root / "fixture"
        self.folder = self.remote / "обсуждения/обмен"
        self.folder.mkdir(parents=True)
        for change in (patch.object(git_source, "_REMOTE", self.remote.as_uri()),
                       patch.dict(os.environ, {"HOME": tmp.name})):
            change.start()
            self.addCleanup(change.stop)
        self.git("init", "--initial-branch=main", "--template=")
        self.git("config", "user.name", "Synthetic")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "uploadpack.allowFilter", "true")
        (self.folder / "OLD.md").write_bytes(b"old")
        self.git("add", ".")
        self.git("commit", "-m", "base")
        self.source = git_source.GitSource(root / "cache")
        self.source.probe()

    def tip(self, num, branch, *names):
        self.git("checkout", "--detach", "main")
        for name in names:
            (self.folder / name).write_bytes(b"\xff" + str(num).encode())
        self.git("add", ".")
        self.git("commit", "-m", f"fixture {num}")
        sha = self.git("rev-parse", "HEAD")
        if branch:
            self.git("update-ref", "refs/heads/" + branch, sha)
        if num:
            self.git("update-ref", f"refs/pull/{num}/head", sha)
        return sha

    def objects(self):
        return self.git("-C", str(self.source._repo), "cat-file",
                        "--batch-all-objects", "--batch-check")

    def test_only_tree_metadata_and_reuse_unchanged_tips(self):
        ask = self.tip(24, "enot-ask-HQ-123", "HQ-123.md")
        self.tip(125, "claude/step", "HQ-123-ответ.md")
        expected = [{"kind": "ACK", "id": "HQ-123", "num": 125},
                    {"kind": "ASK", "id": "HQ-123", "num": 24}]
        self.assertEqual(git_signals(self.source), expected)
        with patch.object(self.source, "_run", wraps=self.source._run) as run:
            self.assertEqual(git_signals(self.source), expected)
            self.assertEqual([call.args[0] for call in run.call_args_list], ["ls-remote"])
        self.git("update-ref", "refs/heads/main", ask)
        self.source.probe()
        self.assertEqual(git_signals(self.source), expected[:1])
        self.assertNotIn(" blob ", self.objects())

    def test_no_unmatched_ambiguous_or_modified_files(self):
        orphan = self.tip(51, "", "HQ-51.md")
        branch_only = self.tip(0, "enot-ask-HQ-Z", "HQ-Z.md")
        self.tip(52, "enot-ask-HQ-52", "OTHER.md")
        self.tip(53, "claude/wrong-kind", "HQ-53.md")
        self.tip(54, "claude/multiple", "HQ-54-ответ.md", "extra.txt")
        self.tip(55, "enot-ask-OLD", "OLD.md")
        self.tip(56, "claude/invalid", "lowercase-ответ.md")
        self.tip(57, "enot-ask-HQ-57", "HQ-57-ответ.md")
        self.tip(58, "claude/length", "A" * 49 + "-ответ.md")
        self.assertEqual(git_signals(self.source), [])
        objects = self.objects()
        for unwanted in (orphan, branch_only, " blob "):
            self.assertNotIn(unwanted, objects)

    def test_six_newest_valid_pr_numbers(self):
        for num in (7, 9, 12, 20, 100, 123, 124):
            self.tip(num, f"enot-ask-HQ-{num}", f"HQ-{num}.md")
        self.tip(125, "claude/ignore", "unrelated.txt")
        self.assertEqual([item["num"] for item in git_signals(self.source)],
                         [124, 123, 100, 20, 12, 9])
        self.assertNotIn(" blob ", self.objects())

    def test_unsupported_filter_after_probe_returns_no_hints(self):
        self.tip(8, "enot-ask-HQ-8", "HQ-8.md")
        self.git("config", "uploadpack.allowFilter", "false")
        self.assertEqual(git_signals(self.source), [])
        self.assertEqual(self.objects(), "")

    def test_cold_start_checks_at_most_twelve_candidates(self):
        archived = self.tip(9, "enot-ask-HQ-9", "HQ-9.md")
        for num in range(10, 22):
            self.tip(num, f"claude/old-{num}", "unrelated.txt")
        self.assertEqual(git_signals(self.source), [])
        self.assertNotIn(archived, self.objects())

    def test_summary_reads_only_matched_ask_and_ack(self):
        from live.git_signals import enrich
        self.git("config","uploadpack.allowAnySHA1InWant","true")
        for num,branch,path,content in (
            (52,"enot-ask-X","X.md","# X · queued\n\nДата\n\nПроверка."),
            (53,"claude/x","X-ответ.md","# X · answered\n\nДата\n\n## Ответ\n\n**Готово.**"),
        ):
            self.git("checkout","--detach","main")
            (self.folder/path).write_bytes(content.encode())
            self.git("add",".")
            self.git("commit","-m","fixture")
            sha=self.git("rev-parse","HEAD")
            self.git("update-ref","refs/heads/"+branch,sha)
            self.git("update-ref",f"refs/pull/{num}/head",sha)
        hints=enrich(self.source,git_signals(self.source))
        self.assertEqual([s["text"] for s in hints],["Готово.","Проверка."])
        self.assertEqual(self.objects().count(" blob "),2)
        with patch.object(self.source,"_selected",side_effect=AssertionError):
            self.assertEqual(enrich(self.source,git_signals(self.source)),hints)

"""Local, bounded failures only. No actual resource exhaustion."""
import errno
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import anchor_review as ar
from test_frame_changes import movie


class ReviewLimits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name) / "a private.mp4"
        movie(cls.path)

    def reason(self, result, reason):
        self.assertEqual(set(result), {"stage", "note", "reason", "state"})
        self.assertEqual(result["state"], "unavailable")
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(result["reason"], reason)

    def test_long_audio(self):
        # Just 1500 pictures. The audio alone exceeds the clock table.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "long.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi",
                            "-i", "color=s=96x64:r=1/2:d=3000", "-f", "lavfi",
                            "-i", "anullsrc=r=48000:cl=mono:d=3000", "-t", "3000",
                            "-c:v", "libx264", "-threads", "1", "-c:a", "aac",
                            "-fs", "4000000", str(path)], check=True, timeout=30)
            self.reason(ar.review(path), "limit")

    def test_resources(self):
        for target in ("line_strength", "segment_hints", "motion_context"):
            for error, code in [(MemoryError(), "memory"),
                                (OSError(errno.ENOSPC, "private"), "disk"),
                                (subprocess.TimeoutExpired("private", 2), "timeout")]:
                with self.subTest(target=target, code=code), patch.object(
                        ar.timing, target, side_effect=error):
                    self.reason(ar.review(self.path), code)

    def test_cleanup(self):
        real = tempfile.TemporaryDirectory.cleanup
        def fail(directory):
            real(directory)
            raise PermissionError("private")
        with patch.object(tempfile.TemporaryDirectory, "cleanup", fail):
            with patch.object(ar.timing, "LIMIT", 1):
                self.reason(ar.review(self.path), "limit")
            self.reason(ar.review(self.path), "temporary")

    def test_source_read(self):
        original = Path.open
        calls = []
        def deny(path, *args, **kwargs):
            if path == self.path:
                calls.append(1)
                if len(calls) == 2:
                    raise PermissionError("private")
            return original(path, *args, **kwargs)
        with patch.object(Path, "open", deny):
            self.reason(ar.review(self.path), "input")

    def test_growth(self):
        original = Path.open
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "test.mp4"
            source.write_bytes(self.path.read_bytes())
            def inject(path, *args, **kwargs):
                stream = original(path, *args, **kwargs)
                if path.name == "input.mp4" and args == ("xb",):
                    write = stream.write
                    def once(data):
                        with original(source, "ab") as extra:
                            extra.write(b"x")
                        stream.write = write
                        return write(data)
                    stream.write = once
                return stream
            with patch.object(Path, "open", inject):
                self.reason(ar.review(source), "changed")

    def test_arguments(self):
        run = subprocess.run([sys.executable, "-B", ar.__file__, "a", "private.mp4"],
                             capture_output=True, timeout=10)
        self.assertNotEqual(run.returncode, 0)
        self.assertEqual(run.stderr, b"")
        self.reason(json.loads(run.stdout), "input")

    def test_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n, rate, seconds in [(1800, 30, "60"), (1801, 60, "30.017"), (601, 10, "60.1")]:
                with self.subTest(frames=n):
                    path = Path(tmp) / f"{n}.mp4"
                    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi",
                                    "-i", f"color=s=96x64:r={rate}:d={seconds}", "-f", "lavfi",
                                    "-i", f"anullsrc=r=48000:cl=mono:d={seconds}", "-t", seconds,
                                    "-frames:v", str(n), "-c:v", "libx264", "-threads", "1",
                                    "-c:a", "aac", "-fs", "2000000", str(path)],
                                   check=True, timeout=30)
                    count = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams",
                                                     "v:0", "-show_entries", "stream=nb_frames",
                                                     "-of", "csv=p=0", str(path)], timeout=10)
                    self.assertEqual(int(count), n)
                    before = ar.media.fingerprint(path)
                    result = ar.review(path)
                    self.assertEqual(ar.media.fingerprint(path), before)
                    if n == 1800:
                        self.assertEqual(result["state"], "local_only", result.get("reason"))
                        self.assertEqual(len(result["anchor_trace"]["rows"]), n)
                    else:
                        self.reason(result, "limit")

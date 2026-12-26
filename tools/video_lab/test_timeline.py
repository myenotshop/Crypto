"""Run with python -m unittest discover -s tools/video_lab -p test_timeline.py."""
import unittest
from timeline import inspect_tsv


class TimelineTests(unittest.TestCase):
    raw = "1\t0:01\t спершу \r\n2\t0:01\tні\t0,705\r\n3\t0:13\tдалі\r\n".encode()

    def test_lossless(self):
        data = inspect_tsv(self.raw, expected=3)
        self.assertEqual([r["text"] for r in data["rows"]], [" спершу ", "ні\t0,705", "далі"])
        self.assertEqual(data["same_second"], 1)
        self.assertEqual(data["intervals_to_check"],
                         [{"from_row": 2, "to_row": 3, "start_difference_s": 12}])
        self.assertIsNone(data["end_s"])
        self.assertFalse(data["screen_checked"] or data["audio_checked"])

    def test_bad_input(self):
        for raw in (b"", b"1\t0:60\ta", b"1\t1:60:00\ta", b"1\t1:00\t ",
                    b"2\t0:05\tx", b"1\t0:02\tx\n2\t0:01\ty",
                    b"1\t0:00\tx\n3\t0:01\ty", b"1\t0:00\tx\n\n", b"\xff"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                inspect_tsv(raw)

    def test_truncated_tail(self):
        with self.assertRaises(ValueError):
            inspect_tsv(self.raw.split(b"3\t")[0], expected=3)

    def test_other_version(self):
        original = inspect_tsv(self.raw)
        with self.assertRaises(ValueError):
            inspect_tsv(self.raw.replace(b"705", b"750"), digest=original["sha256"])

    def test_hours_and_bom(self):
        data = inspect_tsv(b"\xef\xbb\xbf1\t2:07:40\tx")
        self.assertEqual(data["rows"][0]["start_s"], 7660)
        self.assertFalse(data["expected_count_checked"])

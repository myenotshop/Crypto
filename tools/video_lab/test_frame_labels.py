"""Compare the report with known bytes and independently extracted MP4 frames."""
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

import anchor_review
from anchor_trace import trace


def sequence(frames, cut=None, busy=(), locate=lambda *args: {}):
    times = [i + int(cut is not None and i >= cut) for i in range(len(frames))]
    source = dict(state="local_only", breaks=[] if cut is None else [dict(frame=cut)],
                  busy=[dict(first=a, last=b) for a, b in busy],
                  checked_transitions=len(times)-1-int(cut is not None))
    return trace([(t, t+1) for t in times], source, frames.__getitem__, (4, 4), locate)["rows"]


def clip(path, lossless, faint=False):
    raw = []
    for i in range(32):
        frame = bytearray([128]) * (192*96*3//2)
        if 3 <= i < 14 or 16 <= i < 20:
            frame[20*192+16:20*192+176] = bytes([130 if faint else 212])*160
        if not faint and 6 <= i < 9:
            frame[192*96+100] = 180
        raw.append(bytes(frame))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo",
                    "-pix_fmt", "yuv420p", "-s", "192x96", "-r", "20", "-i", "-",
                    "-f", "lavfi", "-i", "sine=frequency=520:r=48000:d=1.85",
                    "-vf", "select='not(between(n,12,16))'", "-fps_mode", "vfr",
                    "-c:v", "libx264", "-bf", "0", "-threads", "1",
                    "-crf", "0" if lossless else "38", "-c:a", "aac", str(path)],
                   input=b"".join(raw[:12]+[raw[11]]*5+raw[12:]), timeout=20, check=True)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    buf = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
                                   "-an", "-fps_mode", "passthrough", "-pix_fmt", "yuv420p",
                                   "-f", "rawvideo", "-"], timeout=20)
    step = len(raw[0])
    decoded = [buf[i:i+step] for i in range(0, len(buf), step)]
    result = anchor_review.review(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise AssertionError("changed input")
    return raw, decoded, result


class FrameLabels(unittest.TestCase):
    def test_planes(self):
        for offset, plane in [(0, "Y"), (16, "U"), (23, "V")]:
            frames = [bytes(offset)+bytes([v])+bytes(23-offset) for v in (0,1,1,2,0,0)]
            rows = sequence(frames)
            self.assertEqual([r["previous_changed"] for r in rows],
                             [None, True, False, True, True, False])
            self.assertEqual([r["anchor_changed"] for r in rows],
                             [None, True, True, True, False, False])
            self.assertIn(plane, rows[1]["label"])
            self.assertIn("совпадает с предыдущим", rows[2]["label"])
            self.assertIn("Возврат к опоре 0", rows[4]["label"])
            self.assertIn("Сжатие", rows[5]["label"])

    def test_gap_busy_overload(self):
        rows = sequence([bytes([n])*24 for n in range(6)], 2, [(2, 3)], lambda *a: None)
        self.assertIsNone(rows[2]["previous_changed"])
        self.assertIn("разрыв", rows[2]["label"])
        self.assertIsNone(rows[3]["anchor_changed"])
        self.assertTrue(rows[3]["previous_changed"])
        self.assertEqual(rows[4]["state"], "overload")
        self.assertTrue(rows[4]["anchor_changed"])
        self.assertIn("опоры 3", rows[4]["label"])
        self.assertIn("отрезков", rows[4]["label"])

    @unittest.skipIf(anchor_review.timing.np is None, "optional numpy")
    def test_decoded(self):
        with tempfile.TemporaryDirectory() as tmp:
            for n, args in enumerate([(True, False), (False, False), (False, True)]):
                raw, data, result = clip(Path(tmp)/f"{n}.mp4", *args)
                self.assertEqual(result["state"], "local_only", result.get("reason"))
                if args[0]:
                    self.assertEqual(data, raw)
                rows = result["anchor_trace"]["rows"]
                self.assertEqual(len(data), len(raw))
                self.assertEqual(len(rows), len(data))
                self.assertEqual(rows[11]["hold"], result["timing"]["holds"][0])
                self.assertEqual(rows[12]["previous_hold"], rows[11]["hold"])
                self.assertIn("0.3", rows[12]["label"])
                self.assertIsNone(rows[13]["previous_hold"])
                for i, row in enumerate(rows):
                    for key, ref in (("previous", i-1), ("anchor", row["anchor"])):
                        expected = None if ref < 0 or ref == i else data[i] != data[ref]
                        self.assertIs(row[key+"_changed"], expected)
                        if expected is None:
                            continue
                        for p, lo, hi in [("y",0,18432), ("u",18432,23040), ("v",23040,27648)]:
                            count = sum(a != b for a,b in zip(data[i][lo:hi], data[ref][lo:hi]))
                            self.assertEqual(row[key+"_delta"][p], count)

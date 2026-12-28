"""V56. Synthetic data only. Run directly for the compression comparison."""
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from test_clip_detail import ct, np, scene, encode


def levels(raw):
    out = raw.copy()
    for i in range(7, 96, 16):
        out[i, 74+i%19, 53:153] = 70 if i % 32 == 7 else 110
    return out


@unittest.skipIf(np is None, "requires NumPy")
class Lines(unittest.TestCase):
    def test_phase_polarity_edges(self):
        a = np.full((132, 132), 130, dtype="u1")
        for phase in range(16):
            for row in (0, 2, 16, 129, 131):
                for delta in (-20, 20, 10):
                    b = a.copy()
                    b[row, phase:phase+100] = 130 + delta
                    for x in (b, b.T):
                        self.assertEqual(ct.line_strength(a, x.tobytes(), a.shape), abs(delta))

    def test_blind_spots(self):
        a = np.full((128, 128), 100, dtype="u1")
        for index in [([64, 67], slice(None)), (slice(40, 70), slice(None)),
                      (np.arange(100), np.arange(100)), (80, slice(0, 100, 2))]:
            b = a.copy()
            b[index] += 20
            self.assertLessEqual(ct.line_strength(a, b, a.shape), 10)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs x264")
    def test_independent_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip, src = Path(tmp)/"a.mp4", Path(tmp)/"b.mp4"
            raw = scene()
            x = levels(raw)
            x[10, 70, 50:160] = 190
            encode(clip, raw, 18)
            encode(src, x, 18)
            good = ct.compare(clip, src)
            self.assertFalse(good['review_credit'])
            self.assertTrue(good['picture_detail']['changes'])
            hits = good['faint_lines']['changes']
            self.assertTrue(any(h['original_frame'] == 7 and h['original_s'] == .28 for h in hits))
            with patch.object(ct, 'line_strength', side_effect=ct.media.IntakeError("decode")):
                bad = ct.compare(clip, src)
            failed = bad.pop('faint_lines')
            self.assertEqual((failed['state'], failed['unchecked_original_frames']), ('unavailable', 96))
            good.pop('faint_lines')
            # Both optional scans depend on the same contrast calculation.
            self.assertEqual(good.pop('source_lines')['state'], 'local_only')
            failed_source = bad.pop('source_lines')
            self.assertEqual((failed_source['state'], failed_source['checked_transitions']),
                             ('unavailable', 0))
            self.assertEqual(good, bad)


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        raw = scene()
        target = np.arange(7, 96, 16)
        for crf in (24, 28, 32):
            clip = Path(tmp)/f"clip{crf}.mp4"
            encode(clip, raw, crf)
            for edited in (False, True):
                src = Path(tmp)/f"source{crf}{edited}.mp4"
                encode(src, levels(raw) if edited else raw, 18)
                with ct.detail_reader(clip, (320, 180), 96) as a, ct.detail_reader(src, (320, 180), 96) as b:
                    peaks = np.array([(max(ct.detail_scores(a(i), b(i), (320, 180))),
                                       ct.line_strength(a(i), b(i), (320, 180))) for i in range(96)])
                hits = np.column_stack((peaks[:, 0] > 24, peaks[:, 0] > 12, peaks[:, 1] > 10))
                print(crf, edited, hits.sum(0), hits[target].sum(0))


if __name__ == "__main__":
    benchmark()

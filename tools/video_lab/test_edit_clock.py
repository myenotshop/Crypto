"""V42. Local synthetic edit list fixtures, independent image and PCM oracles."""
from fractions import Fraction
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from action import export
import media
from review import build
from test_action_geometry import ff
from test_integrity import decoded
from test_journal import js
from test_navigation import DOM
from test_review_geometry import CHECK, RESTORE
from verify import verify


class Edits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def source(self, codec="flac", b=2, extra=()):
        src = self.root / (codec+".mp4")
        ff("-f", "lavfi", "-i", "testsrc2=s=128x96:r=16:d=6",
           "-f", "lavfi", "-i", "aevalsrc=0.4*sin(2*PI*(315*t+23*t*t)):s=48000:d=6",
           "-vf", "select='not(between(n,17,54))'", "-fps_mode", "vfr",
           "-c:v", "libx264", "-bf", str(b), "-g", "96", "-c:a", codec,
           "-strict", "-2", *extra, src)
        return src

    def cut(self, src, t):
        out = self.root / (src.stem+str(t)+".mp4")
        ff("-ss", str(t), "-i", src, "-c", "copy", "-strict", "-2", out)
        return out

    def test_independent(self):
        src = self.source()
        cut = self.cut(src, 1.875)
        info = media.inspect_media(cut)
        self.assertEqual(info["audio_minus_video_s"], 0)
        self.assertIn("mp4_clock_shift", info["flags"])
        self.assertEqual(info["edit_clock"]["video_delta_s"], "-25/16")
        # Full, lossless PCM comparison and every retained frame. No ffprobe
        # timestamps used to derive either position in the source.
        pcm = ("-vn", "-f", "s16le")
        self.assertEqual(decoded(src, *pcm)[90000*2:], ff("-threads:a", "1", "-i", cut, *pcm, "-"))
        raw = ("-an", "-fps_mode", "passthrough", "-pix_fmt", "yuv420p", "-f", "rawvideo")
        stride = 128*96*3//2
        self.assertEqual(decoded(src, *raw)[17*stride:], decoded(cut, *raw))
        self.assertEqual(Fraction(90000,48000)-Fraction(55,16), Fraction(-25,16))
        with self.assertRaisesRegex(media.IntakeError, "mp4_clock_shift"):
            export(cut, self.root, 0, 200, 400, 700)

    def test_controls(self):
        for codec, b in [("aac", 0), ("flac", 2)]:
            src = self.source(codec, b)
            for t, delta in [(None, "0"), (.5, "0"), (1, "0"), (1.875, "-25/16"),
                             (3.4375, "0"), (4.125, "0"), (4.15625, "-1/32")]:
                with self.subTest(codec=codec, t=t):
                    report = media.inspect_media(src if t is None else self.cut(src, t))
                    self.assertEqual(report["edit_clock"].get("video_delta_s"), delta)
                    self.assertEqual(report["edit_clock"]["state"], "shift" if delta != "0" else "aligned")

    def test_unknown(self):
        source = self.source(extra=("-movflags", "frag_keyframe+empty_moov"))
        self.assertEqual(media.inspect_media(source)["edit_clock"]["state"], "unknown")
        clean = self.source("alac")
        with patch.object(media, "CLOCK_LIMIT", 3):
            self.assertNotIn("video_delta_s", media.inspect_media(clean)["edit_clock"])
        with self.assertRaisesRegex(media.IntakeError, "mp4_clock_unknown"):
            export(source, self.root, 0, 200, 400, 700)
        for tag, offset, value in [(b"elst", 16, 32768), (b"stts", 8, 2**32-1),
                                   (b"stco", 8, 0), (b"stsz", 8, 0)]:
            data = bytearray(clean.read_bytes())
            struct.pack_into(">I", data, data.index(tag)+4+offset, value)
            bad = self.root/"bad.mp4"
            bad.write_bytes(data)
            with self.assertRaises(ValueError):
                media._clock_tables(bad, {0: self.track(), 1: self.track(True)})

    def track(self, audio=False):
        return media.Track(dict(index=int(audio), codec_type="audio" if audio else "video",
                                time_base="1/48000" if audio else "1/16384", sample_rate="48000"))

    def test_partial_duplicate_and_drift(self):
        for change in [None, dict(pkt_pos=40), dict(pkt_size=3), dict(pts=11), dict(pts="N/A")]:
            track = self.track()
            with patch.object(media, "_clock_tables", return_value={0: [(40, 5, 0, 10), (45, 5, 10, 10)]}):
                check = media.EditClock(None, {0: track})
            track.count = 1
            check.observe(track, dict(pts=0, pkt_pos=40, pkt_size=5))
            if change:
                track.count = 2
                check.observe(track, {**dict(pts=10, pkt_pos=45, pkt_size=5), **change})
            self.assertNotIn("video_delta_s", check.report({0: track}))

    def test_two_pages(self):
        cut = self.cut(self.source(), 1.875)
        ready = build(cut, self.root)
        verify(ready, cut)
        pair = {}
        for side in "AB":
            page = ready / side / "index.html"
            saved = js(page, """
assert.match(el("gate").textContent,/1562,5 мс раньше/);
el("cross").onclick();
assert.match(el("activity").textContent,/сверка закрыта/);
assert.deepEqual(jointly({heard:[[0,1]],screen:[[0,4]]}),[]);
""" + CHECK, side=side)
            self.assertEqual(json.loads(saved)["editClock"]["video_delta_s"], "-25/16")
            _, own = json.loads(js(page, RESTORE, saved, side))
            self.assertIn("1562,5 мс раньше", own["warnings"])
            self.assertEqual(own["gaps"]["cross"], [own["scale"][1:3]])
            pair[side] = own
        html = Path(__file__).with_name("compare.html").read_text(encoding="utf8")
        script = html.split("<script>")[1].split("</script>")[0]
        code = DOM+script+"\nconst pair="+json.dumps(pair)+""";
const state=advance(pair);
display(state);
assert.equal(field("summary").textContent.split("1562,5 мс раньше").length,3);
for(const side of "AB")for(const k of ["screen","sound"])pair[side].gaps[k]=[];
assert.throws(()=>decision(state,"A1","B1","Согласие","А","тест",Array(3).fill(options[1])));
"""
        subprocess.run(["node", "-"], input=code.encode(), check=True, timeout=15)

    def test_delayed_track(self):
        src = self.root/"delay.mp4"
        ff("-f", "lavfi", "-i", "testsrc2=s=128x96:r=16:d=3",
           "-itsoffset", "0.25", "-f", "lavfi", "-i", "sine=f=440:r=48000:d=2",
           "-c:a", "flac", "-strict", "-2", "-c:v", "libx264", src)
        r = media.inspect_media(src)
        self.assertEqual(r["audio_minus_video_s"], .25)
        self.assertIn("av_offset", r["flags"])
        self.assertEqual(r["edit_clock"]["state"], "aligned")

    def test_sign_and_audio_guard(self):
        tables = {0: [(100, 10, 0, 1024)], 1: [(120, 5, 0, 32)]}
        tracks = {0: self.track(), 1: self.track(True)}
        for sound in (0, 48):
            with patch.object(media, "_clock_tables", return_value=tables):
                check = media.EditClock(None, tracks)
            tracks[0].count = tracks[1].count = 1
            check.observe(tracks[0], dict(pts=1024, pkt_pos=100, pkt_size=10))
            check.observe(tracks[1], dict(pts=sound, pkt_pos=120, pkt_size=5, nb_samples=32))
            result = check.report(tracks)
            if sound:
                self.assertNotIn("video_delta_s", result)
            else:
                self.assertEqual(result["video_delta_s"], "1/16")
                self.assertIn("позже", result["note"])

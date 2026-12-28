"""Half-open cue timing. No source lesson, browser or network required."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from review import build, mark_stretches
from test_alignment import encode
from test_journal import js
from verify import verify


class CueTiming(unittest.TestCase):
    def test_unknown_and_gap(self):
        for gap in (False, True):
            frames = [[i, i, None, [], "continuous", i+1] for i in range(15) if i != 7]
            frames[7][4] = "gap" if gap else "unknown"
            if not gap:
                frames[6][5] = None
            intervals = [dict(kind="gap", from_s=7, to_s=8)] if gap else []
            track = dict(kind="video", intervals=intervals, hold_threshold_s=4, stretch_threshold_s=3)
            cues = [dict(start_pts_s=a, end_pts_s=b, flags=[]) for a, b in
                    [(5, 6), (5, 7), (6, None), (7, None), (8, None), (5, 9)]]
            mark_stretches(frames, dict(captions=dict(rows=cues), media=dict(streams=[track])))
            expected = [7, 8, "gap"] if gap else [6, 8, "spacing"]
            self.assertEqual([c.get("video_hint") for c in cues],
                             [None]+[None if gap else expected]*2+[expected, None, expected])
            self.assertEqual(cues[3]["flags"], ["video_discontinuity" if gap else "video_timing_change"])
            self.assertIsNone(cues[3]["end_pts_s"])
            self.assertEqual(frames[6][5], 7 if gap else None)

    @unittest.skipUnless(shutil.which("node"), "Node required")
    def test_local_frame(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sub = root/"test.srt"
            spans = [(620, 640), (639, 641), (640, 680), (650, 660), (680, 700)]
            sub.write_text("".join(f"{i}\n00:00:01,{a} --> 00:00:01,{b}\ntext{i}\n\n"
                                   for i, (a, b) in enumerate(spans, 1)), encoding="utf8")
            for slow in (False, True):
                src = root/f"{slow}.mp4"
                keep = "not(eq(n,83))" if slow else "1"
                encode(src, "-f", "lavfi", "-i", "testsrc2=s=96x64:r=50:d=2",
                       "-f", "lavfi", "-i", "sine=f=510:r=48000:d=2",
                       "-vf", f"select='if(lt(n,70),not(mod(n,2)),{keep})'",
                       "-fps_mode", "vfr", "-c:v", "libx264", "-bf", "0", "-c:a", "aac")
                ready = build(src, root, budget=0, captions=sub, clock="video")
                verify(ready, src)
                for side in "AB":
                    rows = json.loads((ready/side/"speech/result.json").read_bytes())["captions"]["rows"]
                    self.assertEqual([r["number"] for r in rows if "video_timing_change" in r["flags"]],
                                     [2, 3, 4] if slow else [])
                    js(ready/side/"index.html", """
const pauses=screenChanges(f,d.threshold).suspects;
assert.equal(pauses.length,Number(saved));
for(const b of el("cues").children){
 b.onclick();
 const cue=chosenCue, t=target, wav=a.currentTime;
 const hit=!!Number(saved)&&[2,3,4].includes(cue.number);
 assert.equal(!el("cueTiming").hidden,hit);
 assert.equal(b.textContent.includes("PTS 1.64–1.68"),hit);
 if(!hit)continue;
 assert.deepEqual(cue.video_hint.slice(0,2),pauses[0].slice(0,2));
 assert.match(el("note").textContent,/1.64–1.68/);
 el("cueTiming").onclick();
 assert.equal(target,1.64);assert.equal(chosenCue,null);
 assert.equal(el("cueReturn").hidden,false);
 el("cueReturn").onclick();
 assert.equal(chosenCue,cue);assert.equal(target,t);assert.equal(a.currentTime,wav);
 assert.equal(JSON.parse(snapshot()).cue,cue.number);
 assert.equal(marks.length,0);
}
""", str(int(slow)), side)

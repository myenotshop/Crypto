"""Real synthetic container clocks, simulated player events. No device or network."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from review import build
from test_navigation import DOM


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "Node and ffmpeg required")
class WavClock(unittest.TestCase):
    def test_clocks(self):
        cases = [
            ("libopus", 48000, 1, 0), ("libopus", 48000, 2, 0),
            ("libopus", 48000, 1, .225), ("libvorbis", 44100, 1, 0),
            *(("aac", hz, ch, 0) for hz in (44100, 48000) for ch in (1, 2)),
        ]
        for codec, hz, channels, delay in cases:
            with self.subTest(case=(codec, hz, channels, delay)), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                mp4 = codec == "aac"
                path = root / ("tone.mp4" if mp4 else "tone.webm")
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n",
                                "-f", "lavfi", "-i", "color=c=gray:s=64x48:r=6:d=2",
                                "-itsoffset", str(delay), "-f", "lavfi", "-i",
                                f"sine=frequency=513:sample_rate={hz}:duration=1.367",
                                "-ac", str(channels), "-c:a", codec,
                                "-c:v", "libx264" if mp4 else "libvpx-vp9", str(path)],
                               timeout=30, check=True)
                html = (build(path, root) / "A/index.html").read_text(encoding="utf8")
                data = html.split('type="application/json">')[1].split("</script>")[0]
                setup = DOM + 'document.getElementById("data").textContent=' + json.dumps(data) + ';\n'
                script = html.split("<script>")[1].split("</script>")[0]
                subprocess.run(["node", "-"], input=(setup + script + CHECK).encode(),
                               timeout=15, check=True)


CHECK = """
assert.ok(wavLength>1 && wavLength<2);
a.volume=1;a.readyState=4;a.playbackRate=1;
for(const key of (separate.length?["left","right"]:["sound"])){
 if(key!=="sound"){el("channel").value=key;el("channel").onchange()}
 a.currentSrc=a.src;a.play();a.ended=false;
 for(let i=0;i<=4;i++){
  a.currentTime=i*wavLength/4;
  if(i===4){a.pause();a.ended=true}
  listen(i*wavLength*250);
 }
 listen(wavLength*1000+1,true);
}
el("confirmSound").onclick();
assert.ok(page().heard.length);
assert.deepEqual(minus(audioBase,page().heard),[]);
assert.equal(page().heard.at(-1)[1],Math.min(audioEnd,wavStart+wavLength));
assert.deepEqual(gaps(page()).sound,minus(domain,audioBase));
if(audioEnd>wavStart+wavLength)assert.ok(el("overall").textContent.includes("Вне WAV"));
console.log(audioTrack.codec,audioTrack.channels,"PTS minus WAV (ms)",(audioEnd-wavStart-wavLength)*1000);
"""

"""V20. Linux resource benchmark on a disposable generated lesson. No user inputs."""
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
import wave
from hashlib import sha256

from review import build
import screen

FPS = 4
SECONDS = 1800
CUT = FPS * SECONDS // 2
END = FPS * SECONDS
MARKS = {1, CUT-1, CUT+8, END-1} | {n for n in range(900, END, 900) if n != CUT}
TEXT = ["Линия", "Уровень 30", "Нет, 13", "Пауза", "Вернулись", "Проверить звук", "Хвост"]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def fixture(root):
    movie = root/"chart.webm"
    pulses = "+".join(f"eq(n,{n})" for n in sorted(MARKS))
    graph = ("drawgrid=w=20:h=16:t=1:c=gray,"
             "drawbox=x=15:y=43:w=126:h=1:c=white:t=fill,"
             "drawbox=x=67:y=32:w=4:h=32:c=green:t=fill,"
             "drawbox=x=94:y=30:w=4:h=4:c=white:t=fill:enable='"+pulses+"',"
             "select='not(between(n,3600,3607))'")
    subprocess.run(["ffmpeg","-nostdin","-v","error","-n","-f","lavfi","-i",
                    f"color=c=black:s=160x96:r={FPS}:d={SECONDS}","-f","lavfi","-i",
                    f"sine=f=440:r=48000:d={SECONDS}","-vf",graph,
                    "-af","volume=0:enable='between(t,200,300)',aselect='not(between(t,1200,1202))'",
                    "-fps_mode","passthrough","-c:v","libvpx-vp9","-lossless","1",
                    "-deadline","realtime","-cpu-used","8","-threads","2","-c:a","libopus",
                    str(movie)],check=True,timeout=300)
    sub = root/"notes.tsv"
    stamps = ["0:00","14:59","14:59","15:01","15:02","20:01","29:59"]
    sub.write_text("".join(f"{i}\t{s}\t{line}\n" for i,(s,line) in
                           enumerate(zip(stamps,TEXT),1)),encoding="utf8")
    return movie, sub


def check(ready, movie, sub):
    a = ready/"A"
    def read(name):
        return json.loads((a/name).read_bytes())
    speech = read("speech/result.json")
    cues = speech["captions"]["rows"]
    require([c["text"] for c in cues] == TEXT and (a/"speech/source.tsv").read_bytes()
            == sub.read_bytes(), "correction")
    for i, flag in [(2,"same_start"), (3,"video_discontinuity"), (5,"audio_discontinuity")]:
        require(flag in cues[i]["flags"], (i, cues[i]))
    require(not speech["captions"]["speech_verified"], "unearned speech")
    with wave.open(str(a/"speech/sound.wav")) as w:
        count = w.getnframes()
        require(w.getframerate() == 16000 and abs(count-SECONDS*16000) < 64, count)
        for sec, active in [(0,True),(225,False),(1199,True),(1201,False),
                            (1203,True),(1799.9,True)]:
            w.setpos(round(sec*16000))
            peak = max(abs(n) for n in memoryview(w.readframes(1600)).cast("h"))
            require((peak > 500 if active else peak < 100), (sec, peak))
    report = read("screen/screen.json")
    require(not report["screen_checked"], "unearned screen")
    indices = [n for n in range(END) if not CUT <= n < CUT+8]
    expected = {n for j,n in enumerate(indices) if j and
                ((n in MARKS) != (indices[j-1] in MARKS))}
    found, gaps = set(), []
    with (a/"screen/frames.jsonl").open(encoding="utf8") as rows:
        for j,(n,line) in enumerate(zip(indices,rows,strict=True)):
            row = json.loads(line)
            if not j:
                start = row["from_s"]
            require(row["index"] == j and abs(row["from_s"]-start-n/FPS)<.001, n)
            if row.get("boundary") == "gap":
                gaps.append(n)
            if row["hits"]:
                found.add(n)
                for key in ("before","after"):
                    require(row[key] and (a/"screen"/row[key]).is_file(), ("pair", n))
    require(gaps == [CUT+8], gaps)
    require(found == expected, (expected-found,found-expected))
    require(report["incomplete_pairs"] == 0, "missing pair")
    return dict(frames=len(indices),changes=len(found),missed=len(expected-found),
                extra=len(found-expected),gaps=gaps,cues=len(cues),samples=count,
                flags=speech["media"]["flags"],log=report["log_sha256"],
                wav=speech["sound"]["sha256"],source=sha256(movie.read_bytes()).hexdigest())


def measure(root):
    movie, sub = root/"chart.webm", root/"notes.tsv"
    start = time.monotonic()
    ready = build(movie, root, captions=sub, clock="video")
    elapsed = time.monotonic()-start
    rss = [resource.getrusage(k).ru_maxrss for k in (resource.RUSAGE_SELF,resource.RUSAGE_CHILDREN)]
    sizes = sum(p.stat().st_size for p in ready.rglob("*") if p.is_file())
    result = check(ready, movie, sub)
    print(json.dumps(dict(result,seconds=round(elapsed,3),rss_KiB=rss,ready_bytes=sizes,
                          source_bytes=movie.stat().st_size,numpy=screen.np is not None)))


if __name__ == "__main__":
    if sys.argv[1:] == ["worker"]:
        measure(Path.cwd())
    else:
        with tempfile.TemporaryDirectory() as tmp:
            fixture(Path(tmp))
            results = []
            for flags in ([],["-S"]):
                out = subprocess.check_output([sys.executable,"-B",*flags,
                                               str(Path(__file__).resolve()),"worker"],
                                              cwd=tmp,timeout=1200,text=True)
                print(out.splitlines()[-1],flush=True)
                results.append(json.loads(out.splitlines()[-1]))
            require(not results[1]["numpy"], "fallback not tested")
            for key in ("source","log","wav"):
                require(results[0][key] == results[1][key], key)

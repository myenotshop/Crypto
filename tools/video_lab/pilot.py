"""Reproducible local acceptance sample, never touches existing lessons."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import wave
from array import array
import sys

from media import IntakeError
from review import build
from speech import local
from verify import verify


# Explicit manual reference, frame 0 is the baseline. Negative examples
# include every other transition, even with codec noise.
CASES = {
    "reference.mp4": [2, 3, 6, 10, 11, 15, 21, 22],
    "edge.webm": [1, 5, 8, 9, 16, 17, 23],
    "faint.mp4": [3, 4, 7, 12, 13, 18, 19, 23],
}
WORDS = ["Не 15, а 50.", "Чому?", "Чому?", "Исправление в конце."]
TIMES = [(100, 500), (600, 900), (600, 900), (1200, 2350)]


def render(name, i):
    frame = bytearray([40]) * (128 * 72)

    def block(x, y, w, h, level=220):
        for j in range(y, y+h):
            frame[j*128+x:j*128+x+w] = bytes([level])*w

    if name == "reference.mp4":
        if i == 2:
            block(19, 12, 3, 3)
        if i >= 6:
            block(6, 38, 112, 2)
        if i in (10, 11, 12, 13, 14):
            block(40 if i == 10 else 60, 18, 6, 17)
        if i == 21:
            block(106, 61, 8, 6)
    elif name == "edge.webm":
        if 1 <= i < 5:
            block(0, 0, 2, 9)
        if i == 8:
            block(127, 71, 1, 1)
        if i >= 16:
            block(0, 45 if i == 16 else 46, 128, 1)
        if i == 23:
            block(70, 20, 10, 10)
    else:
        if i in (3, 18):
            block(95, 49, 2, 2, 46)
        if i >= 7:
            block(12, 22, 85, 1, 160)
        if i == 12:
            block(13, 4, 4, 4)
        if i == 23:
            block(55, 26, 1, 1, 50)
    return frame


def fixture(root, name):
    path = root / name
    opts = {
        "reference.mp4": ["-f", "lavfi", "-i",
            "aevalsrc=0.5*sin(2*PI*660*t)*between(t\\,1.7\\,1.8):s=16000:d=2.4",
            "-c:v", "libx264", "-qp", "0", "-c:a", "aac"],
        "edge.webm": ["-c:v", "libvpx-vp9", "-lossless", "1"],
        "faint.mp4": ["-c:v", "libx264", "-crf", "32", "-pix_fmt", "yuv420p"],
    }
    frames = b"".join(render(name, i) for i in range(24))
    subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-f", "rawvideo",
                    "-pixel_format", "gray", "-video_size", "128x72", "-framerate", "10",
                    "-i", "-", *opts[name], str(path)], input=frames, timeout=40, check=True)
    return path


def stamp(ms):
    return f"00:00:{ms//1000:02},{ms%1000:03}"


def check(root, name):
    movie = fixture(root, name)
    captions = root / (name + ".srt")
    captions.write_bytes("\n\n".join(
        f"{j+1}\n{stamp(a)} --> {stamp(b)}\n{WORDS[j]}"
        for j, (a, b) in enumerate(TIMES)).encode("utf8"))
    start = time.monotonic()
    ready = build(movie, root, captions=captions, clock="video")
    built = time.monotonic()
    files = verify(ready, movie)
    checked = time.monotonic()
    receipt = json.loads((ready / "receipt.json").read_bytes())
    folder = ready / "A"
    rows = [json.loads(line) for line in (folder/"screen/frames.jsonl").read_bytes().splitlines()]
    speech = json.loads((folder/"speech/result.json").read_bytes())
    cues = speech["captions"]["rows"]
    text_ok = [(r["text"], r["start_pts_s"], r["end_pts_s"]) for r in cues] == [
        (word, a/1000, b/1000) for word, (a, b) in zip(WORDS, TIMES)]
    if (not text_ok or [(r["index"], r["from_s"]) for r in rows] != [(i, i/10) for i in range(24)]):
        raise IntakeError("timeline_or_caption_mismatch")
    pulse = []
    if name == "reference.mp4":
        with wave.open(str(folder/"speech/sound.wav"), "rb") as wav:
            if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (16000, 1, 2):
                raise IntakeError("wav_format")
            for i in range(24):
                samples = array("h", wav.readframes(1600))
                if sys.byteorder == "big":
                    samples.byteswap()
                if len(samples) != 1600:
                    raise IntakeError("short_audio")
                if sum(abs(x) for x in samples)/1600 > 1000:
                    pulse.append(i)
        if pulse != [17]:
            raise IntakeError("pulse_time")
    elif speech["sound"] is not None:
        raise IntakeError("unexpected_audio")
    expected = set(CASES[name])
    hits = {r["index"] for r in rows if r["hits"]}
    saved = {r["index"] for r in rows if r["before"] and r["after"]}
    # Compare all adjacent decoded frames directly, outside the grid detector.
    # Separates vanished input detail from losses during preparation.
    def pixels(path):
        return subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i",
            str(path), "-map", "0:v:0", "-fps_mode", "passthrough", "-pix_fmt", "rgb24",
            "-f", "rawvideo", "-"], timeout=30)

    raw = pixels(movie)
    size = 128*72*3
    if len(raw) != 24*size:
        raise IntakeError("decoded_size")
    frames = [raw[k:k+size] for k in range(0, len(raw), size)]
    changed = {i for i in range(1, 24) if frames[i] != frames[i-1]}
    checked_png = set()
    for i in sorted(saved):
        for key, n in (("before", i-1), ("after", i)):
            filename = f"frame-{n:09d}.png"
            if rows[i][key] != filename:
                raise IntakeError("pair_index")
            if n not in checked_png and pixels(folder/"screen"/filename) != frames[n]:
                raise IntakeError("wrong_picture")
            checked_png.add(n)
    return dict(movie=name, ready=ready.parent.name + "/ready", frames=len(rows),
                positives=len(expected), negatives=len(rows)-1-len(expected),
                missed=sorted(expected-hits), extra=sorted(hits-expected),
                absent_in_decode=sorted(expected-changed), decoded_missed=sorted(changed-hits),
                decoded_extra=sorted(hits-changed), checked_png=len(checked_png),
                without_pair=sorted(expected-saved), pulse_bins=pulse, captions=len(cues),
                build_s=round(built-start, 3), verify_s=round(checked-built, 3),
                input_bytes=movie.stat().st_size, bytes_both=receipt["bytes_both"],
                files_per_copy=files)


def clock_examples(root):
    """Extra playback probes, not included in the three detector benchmarks."""
    cards = []
    for delay in (0, 3):
        path = root / f"clock-{delay}.webm"
        # 8 seconds. Exactly one white flash on the right at frame 40.
        frames = bytearray()
        for n in range(80):
            frame = bytearray([32]) * (128*72)
            x = 96 if n == 40 else 12
            for y in range(20, 52):
                frame[y*128+x:y*128+x+20] = bytes([235])*20
            frames.extend(frame)
        subprocess.run(["ffmpeg", "-nostdin", "-n", "-v", "error", "-f", "rawvideo",
                        "-pixel_format", "gray", "-video_size", "128x72", "-framerate", "10",
                        "-i", "-", "-f", "lavfi", "-i",
                        r"aevalsrc=0.15*sin(2*PI*550*t)*between(t\,4\,4.1):s=48000:d=8",
                        "-pix_fmt", "yuv420p", "-c:v", "libvpx-vp9", "-lossless", "1",
                        "-c:a", "libopus", "-output_ts_offset", str(delay), str(path)],
                       input=frames, timeout=40, check=True)
        mark = path.with_suffix(".srt")
        mark.write_bytes("1\n00:00:04,000 --> 00:00:04,100\nСправа\n".encode())
        ready = build(path, root, captions=mark, clock="video")
        verify(ready, path)
        a = ready / "A"
        speech = json.loads((a/"speech/result.json").read_bytes())
        rows = [json.loads(line) for line in (a/"screen/frames.jsonl").read_bytes().splitlines()]
        pts = speech["captions"]["rows"][0]["start_pts_s"]
        if (len(rows) != 80 or abs(pts-rows[40]["from_s"]) > .00001
                or [r["index"] for r in rows if r["after"]] != [40, 41]):
            raise IntakeError("clock_example")
        link = (a/"index.html").relative_to(root).as_posix()
        cards.append(f'<section><h2>{path.name} · WebM со звуком</h2>'
                     f'<p>Нажмите «Справа» после загрузки. На PTS {pts:g} с кадр №40. '
                     'Столбик должен быть справа и в плеере, и на PNG «После». '
                     'На соседних кадрах он слева. Включите «Реплика с запасом» и послушайте тон.</p>'
                     f'<a href="{link}">Открыть A</a></section>')
    return "".join(cards)


def dashboard(root, results, extra):
    # Only the fixed CASES and internally generated review folder names.
    hints = {
        "reference.mp4": "Перейдите на 1,1 с. Кадр №11, столбик сместился вправо. "
                         "В последней реплике послушайте тон на 1,7–1,8 с и сравните с WAV.",
        "edge.webm": "Без звука. На 0,8 с увеличьте PNG и найдите точку в правом нижнем углу. "
                     "На 2,3 с появляется квадрат.",
        "faint.mp4": "Слабые детали могут исчезнуть при сжатии. Сравните пропуски с тем, "
                     "что уже отсутствует в декодированных кадрах.",
    }
    cards = []
    for r in results:
        links = " ".join(f'<a href="{r["ready"]}/{letter}/index.html">Открыть {letter}</a>'
                         for letter in "AB")
        cards.append(f"""<section><h2>{r['movie']}</h2><p>{hints[r['movie']]}</p>
<p>Пропущено {len(r['missed'])} из {r['positives']} · из ожидаемых исчезло при декодировании
{len(r['absent_in_decode'])} · лишних {len(r['extra'])} из {r['negatives']}</p>
<p>Относительно декодированных кадров пропущено {len(r['decoded_missed'])},
лишних {len(r['decoded_extra'])}. Без пары по сценарию {len(r['without_pair'])}.</p>
{links}</section>""")
    page = root / "start.html"
    page.write_text("""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Енот · Пробный запуск</title>
<style>body{max-width:48rem;margin:auto;padding:1rem;background:#101923;color:#edf3fb;
font:16px/1.5 system-ui}section{background:#192734;padding:1rem;margin:1rem 0;border-radius:12px}
h2{margin:0;color:#88e4cf}a{display:inline-block;padding:.5rem 1rem;color:#102431;
border-radius:6px;background:#92e4cd;font-weight:650}</style>
<h1>Енот · Пробный запуск</h1><p>Три основных искусственных ролика. При сборке сверены обе копии.
Начните с A. Сравните видео с картинками и проверьте звук отдельно.
Просмотр и понимание не проверены. Перед уходом со страницы сохраните свои отметки.</p>"""
                    + "".join(cards) + extra + '<a href="metrics.json">Все измерения</a></html>', encoding="utf8")
    return page


def main():
    parser = argparse.ArgumentParser(description="Создать три коротких контрольных примера")
    parser.add_argument("--clocks", action="store_true", help="Ещё два примера WebM с Opus")
    parser.add_argument("--open", action="store_true", help="Открыть стартовую страницу в Windows")
    parser.add_argument("folder", nargs="?", help="Существующая личная папка на локальном диске")
    args = parser.parse_args()
    if args.folder:
        parent = local(args.folder)
    elif os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        parent = local(os.environ["LOCALAPPDATA"]) / "EnotVideo"
        parent.mkdir(exist_ok=True)
        parent = local(parent)
    else:
        parser.error("Укажите существующую локальную папку")
    root = Path(tempfile.mkdtemp(prefix="pilot-", dir=parent))
    print("Папка проверки", root, flush=True)
    results = [check(root, name) for name in CASES]
    report = json.dumps(results, indent=2)
    (root/"metrics.json").write_text(report, encoding="utf8")
    extra = ""
    if args.clocks:
        try:
            extra = clock_examples(root)
        except (IntakeError, subprocess.SubprocessError, OSError) as exc:
            print("Дополнительная проверка WebM не завершена", type(exc).__name__)
            extra = "<p>Дополнительная проверка WebM не завершена. Проверьте поддержку libopus и свободное место. Не используйте незавершённые примеры.</p>"
    page = dashboard(root, results, extra)
    print(report)
    print("Смотрите missed, extra и without_pair. Завершение команды не означает отсутствие потерь.")

    print("Откройте", page)
    if args.open and os.name == "nt":
        try:
            os.startfile(str(page))
        except OSError:
            print("Откройте start.html вручную.")


if __name__ == "__main__":
    main()

"""Interactive local launcher. Dialogs only collect input, never run shell strings."""
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

from media import IntakeError, fingerprint, inspect_media, local_path
from review import build
from speech import align, local, srt_reference
from verify import check_contents

TITLE = "Енот · Своя запись"
CLOCKS = {"video": "Первый кадр", "audio": "Начало WAV этой подготовки",
          "container": "Начало контейнера", "pts": "Абсолютные PTS"}
MIB = 1024**2


class Cancelled(Exception):
    pass


def required(value):
    if value is None or value == "":
        raise Cancelled
    return value


def dependencies():
    for program in ("ffmpeg", "ffprobe"):
        if not shutil.which(program):
            raise IntakeError("Не найдена программа " + program)
    for name in ("review.html", "review.py", "media.py", "screen.py", "regions.py",
                 "timeline.py", "speech.py", "verify.py"):
        if not Path(__file__).with_name(name).is_file():
            raise IntakeError("Распакуйте всю папку. Отсутствует " + name)


def check_drive(path):
    if os.name == "nt":
        import ctypes
        # Reject UNC and mapped drives before opening a file.
        if not path.is_absolute() or path.drive.startswith("\\") or (
                ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2, 3)):
            raise IntakeError("Выберите файл на локальном диске вне синхронизации.")
    return path


def pick(ui, label, pattern, extensions=None):
    path = check_drive(Path(required(ui.file(label, pattern))))
    return check_drive(local(path, extensions) if extensions else local_path(path))


def srt_status(ref):
    if ref and ref["reference_sha256"]:
        status = "SHA256 SRT совпал с заданным."
        if ref["expected_count"] is not None:
            status += f" Число реплик подтверждено ({ref['expected_count']})."
    elif ref:
        status = f"Совпало только число реплик ({ref['expected_count']}). Текст не проверен."
    else:
        status = "Эталона нет. Полнота SRT не подтверждена."
    return status + " Полнота речи и соответствие звуку не проверены."


def plan(ui):
    movie = pick(ui, "Выберите локальную запись вне облачной папки", "*.mp4 *.webm")
    print("Проверяю запись. Для длинного файла это может занять время.", flush=True)
    report = inspect_media(movie)
    audios = [t for t in report["streams"] if t["kind"] == "audio"]
    if sum(t["kind"] == "video" for t in report["streams"]) != 1:
        raise IntakeError("Нужна одна видеодорожка.")
    video = next(t for t in report["streams"] if t["kind"] == "video")
    audio = next((t for t in report["streams"] if t["kind"] == "audio"), None)
    clocks = dict(video=video["first_pts_s"], audio=audio and audio["first_pts_s"],
                  container=report["start_s"], pts=0)
    modes = {"none": "Без текста", "sub": "Мои субтитры SRT или TSV"}
    if audio:
        modes["asr"] = "Распознать локально доверенным whisper-cli.exe"
    if len(audios) > 1:
        modes = {"none": "Все звуковые дорожки отдельно, без текста"}
    mode = required(ui.choice(movie.name + (" · есть звук" if audio else " · без звука"), modes))
    opts = {}
    expected = {"media": report["sha256"]}
    detail = "Без текста"
    if mode == "sub":
        sub = pick(ui, "Текст в UTF-8", "*.srt *.tsv", (".srt", ".tsv"))
        options = {k: f"{CLOCKS[k]} · {v} с" for k, v in clocks.items() if v is not None}
        prompt = ("Откуда автор считал время? Если не знаете, отмените и выберите «Без текста». "
                  "После монтажа или смены темпа общей поправки может не хватить.")
        if audio:
            prompt += " Ноль WAV может отличаться от начала записи до кодирования."
        clock = required(ui.choice(prompt, options))
        offset = required(ui.offset())
        try:
            cue = align(sub.read_bytes(), sub.suffix.lower(), clocks[clock], video, audio, offset)
        except UnicodeDecodeError:
            raise IntakeError("Для субтитров нужна кодировка UTF-8.") from None
        except ValueError as error:
            if sub.suffix.lower() == ".tsv":
                raise IntakeError("TSV: " + str(error)) from None
            raise IntakeError("Проверьте формат, время и нумерацию субтитров от 1.") from None
        if not cue["rows"] or any("outside_video" in row["flags"] for row in cue["rows"]):
            raise IntakeError("Пустой текст или метки за пределами видео. Проверьте файл и отсчёт.")
        opts.update(captions=sub, clock=clock, offset_ms=offset)
        expected["caption_sha256"] = cue["sha256"]
        detail = (f"Текст — {sub}\nНачало SHA256 выбранного файла — {cue['sha256'][:12]} · {len(cue['rows'])} реплик · "
                  f"{CLOCKS[clock]} {offset:+} мс\nДаже при совпадении времени текст может быть чужим.")
        if sub.suffix.lower() == ".tsv":
            digest, count = ui.reference()
            opts.update(tsv_sha256=digest, tsv_count=count)
            if digest is not None and digest.lower() != cue["sha256"]:
                raise IntakeError("TSV отличается от заданного SHA256.")
            if count is not None and count != len(cue["rows"]):
                raise IntakeError("Число строк TSV отличается от заданного.")
            detail += ("\nSHA256 совпал с заданным." if digest else
                       "\nНет внешней суммы. Полнота TSV не подтверждена.")
        else:
            digest, count = ui.reference("SRT")
            ref = srt_reference(cue["sha256"], len(cue["rows"]), digest, count)
            opts.update(srt_sha256=digest, srt_count=count)
            expected["srt_reference"] = ref
            detail += "\n" + srt_status(ref)
    elif mode == "asr":
        cli = pick(ui, "Только доверенный whisper-cli.exe", "whisper-cli.exe", (".exe",))
        if cli.name.lower() != "whisper-cli.exe":
            raise IntakeError("Нужен whisper-cli.exe из доверенной установки.")
        model = pick(ui, "Локальная модель Whisper", "*.bin", (".bin",))
        opts.update(cli=cli, model=model)
        expected.update(engine_sha256=fingerprint(cli), model_sha256=fingerprint(model))
        detail = f"Будет запущена программа {cli}\nМодель — {model}\nТолько для проверенной установки."
    size = movie.stat().st_size
    sound = f"звук от PTS {clocks['audio']} с" if audio else "нет звука"
    if len(audios) > 1:
        sound = f"Дорожек звука — {len(audios)}. Для каждой будет свой WAV и журнал."
    detail = (f"Видео — {movie}\n{size} байт · SHA256 {report['sha256'][:12]}\n"
              f"Длительность по контейнеру — {report['duration_s']} с · {sound}\n" + detail)
    if report["unprocessed"]:
        detail += "\nЕсть необработанные дорожки, например субтитры. Проверьте оригинал."
    return movie, opts, expected, detail


def run(ui, home, open_file):
    dependencies()
    home = check_drive(local(check_drive(Path(home))))
    movie, opts, expected, detail = plan(ui)
    free = shutil.disk_usage(home).free
    minimum = 2 * movie.stat().st_size
    if free <= minimum:
        raise IntakeError("Нет места даже для двух копий видео.")
    if not ui.confirm(detail + f"\n\nПапка — {home / 'EnotVideo'}\nСвободно {free//MIB} МиБ. "
                      f"Две копии видео займут {minimum/MIB:.2f} МиБ плюс звук, журналы и до "
                      f"1024 МиБ на пары PNG. Сумма восстановления отдельно в {home / 'EnotVideoPins'}. Начните с короткого фрагмента.\nПодготовить обе копии?"):
        raise Cancelled
    for key, field in (("cli", "engine_sha256"), ("model", "model_sha256"),
                       ("captions", "caption_sha256")):
        if key in opts and fingerprint(opts[key]) != expected[field]:
            raise IntakeError("Выбранный файл изменился.")
    if fingerprint(movie) != expected["media"]:
        raise IntakeError("Запись изменилась.")
    parent = home / "EnotVideo"
    parent.mkdir(exist_ok=True)
    if parent.is_symlink() or parent.is_junction():
        raise IntakeError("Выберите локальный профиль без ссылки EnotVideo.")
    work = Path(tempfile.mkdtemp(dir=parent, prefix="record-"))
    print("Готовлю две копии, затем сверю их с оригиналом.", flush=True)

    def check(ready):
        check_contents(ready, movie)
        result = json.loads((ready / "A/speech/result.json").read_bytes())
        if result["asr"] == "mix_loss":
            # No recognizer ran. The selected engine and model have no output to bind.
            expected.pop("model_sha256", None)
            expected.pop("engine_sha256", None)
        if (result["media"]["sha256"] != expected["media"] or
                any(result.get(k) != v for k, v in expected.items() if k != "media")):
            raise IntakeError("Выбранные материалы изменились во время обработки.")

    saved = []

    def save_pin(point, pin):
        vault = home / "EnotVideoPins"
        vault.mkdir(exist_ok=True)
        if vault.is_symlink() or vault.is_junction() or vault.resolve().parent != home:
            raise IntakeError("Проверьте папку контрольных сумм.")
        stamp = vault / (work.name + ".sha256")
        with stamp.open("xb") as out:
            out.write((pin + "\n").encode("ascii"))
            out.flush()
            os.fsync(out.fileno())
        if stamp.read_bytes() != (pin + "\n").encode("ascii"):
            raise IntakeError("Сумма не сохранена.")
        saved.append(f"Recover.cmd → {point} → {stamp}")
        print(saved[0], flush=True)

    try:
        ready = build(movie, work, before_publish=check, selected=expected,
                      checkpoint=save_pin, **opts)
    except (Exception, KeyboardInterrupt):
        hint = (saved[0] if saved else "Нет подтверждённой суммы. Запустите Own.cmd заново.")
        print(hint, flush=True)
        ui.info("Подготовка прервана. Не открывайте pending. " + hint)
        raise
    data = json.loads((ready/"A/speech/result.json").read_bytes())
    if (data["sound"] or {}).get("mix_loss") or any(
            t["sound"]["mix_loss"] for t in data.get("audio_tracks", [])):
        ui.info("При сведении каналов пропал звук. Слушайте левый и правый отдельно. "
                "Распознавание отключено, проблемные интервалы остаются открытыми.")
    stamp = fingerprint(ready/"receipt.json")
    print("SHA256 receipt.json —", stamp, flush=True)
    page = ready / "A/index.html"
    print("Совпали обе копии. Видео", movie.name, expected["media"][:12], flush=True)
    print("Страница A —", page, flush=True)
    note = srt_status(expected["srt_reference"]) + "\n" if "srt_reference" in expected else ""
    try:
        open_file(str(page))
    except OSError:
        ui.info(note + "Не удалось открыть браузер. Откройте вручную\n" + str(page))
    else:
        ui.info(note + f"Обе копии сверены. {movie.name} · {expected['media'][:12]}\nЕсли вкладка не появилась, откройте\n{page}")
    ui.show_stamp(stamp)
    return page


class Dialogs:
    def __init__(self):
        import tkinter as tk
        from tkinter import filedialog, messagebox, simpledialog
        self.root = tk.Tk()
        self.root.withdraw()
        self.tk, self.files, self.msg, self.simple = tk, filedialog, messagebox, simpledialog

    def file(self, label, pattern):
        return self.files.askopenfilename(title=label, filetypes=[(label, pattern)], parent=self.root)

    def choice(self, title, options):
        win = self.tk.Toplevel(self.root)
        win.title(TITLE)
        answer = []
        self.tk.Label(win, text=title, wraplength=440).pack(padx=18, pady=14)
        def choose(key):
            answer.append(key)
            win.destroy()
        for key, label in options.items():
            self.tk.Button(win, text=label, command=lambda k=key: choose(k)).pack(fill="x", padx=16, pady=4)
        self.tk.Button(win, text="Отмена", command=win.destroy).pack(pady=12)
        win.bind("<Escape>", lambda event: win.destroy())
        self.root.wait_window(win)
        return answer[0] if answer else None

    def show_stamp(self, value):
        self.simple.askstring(TITLE, "SHA256 квитанции. Для передачи скопируйте все 64 знака.",
                              initialvalue=value, parent=self.root)

    def stamp(self):
        return self.simple.askstring(TITLE, "Вставьте полный SHA256 квитанции от владельца.",
                                     parent=self.root)

    def reference(self, kind="TSV"):
        unit = "реплик" if kind == "SRT" else "строк"
        while True:
            digest = self.simple.askstring(
                TITLE, f"Заранее сохранённый SHA256 эталонного {kind}. "
                "Если неизвестен, оставьте пустым.", parent=self.root)
            if digest is None:
                raise Cancelled
            digest = digest.strip()
            if not digest or re.fullmatch("[0-9a-fA-F]{64}", digest):
                break
            self.info("Нужны 64 знака SHA256 (0–9, A–F).")
        while True:
            count = self.simple.askstring(
                TITLE, f"Известное число {unit} {kind} или пустое поле.", parent=self.root)
            if count is None:
                raise Cancelled
            count = count.strip()
            if not count:
                return digest or None, None
            if re.fullmatch("[0-9]{1,18}", count) and int(count) > 0:
                return digest or None, int(count)
            self.info(f"Введите положительное целое число {unit} (до 18 цифр).")

    def offset(self):
        return self.simple.askinteger(TITLE, "Поправка в мс. Плюс сдвигает текст позже.",
                                      initialvalue=0, parent=self.root)

    def confirm(self, text):
        return self.msg.askokcancel(TITLE, text, parent=self.root, default="cancel")

    def info(self, text):
        self.msg.showinfo(TITLE, text, parent=self.root)


if __name__ == "__main__":
    try:
        run(Dialogs(), os.environ["LOCALAPPDATA"], os.startfile)
    except Cancelled:
        print("Отменено.")
    except (Exception, KeyboardInterrupt) as exc:
        reasons = {"screen_timeout": "Покадровая проверка превысила 7200 с. Результат не готов. Повторите подготовку с начала.",
                   "size_change": "Размер кадра меняется по ходу записи. Проверьте оригинал целиком.",
                   "metadata": "Проверьте формат и целостность записи.",
                   "decode": "Ошибка декодирования видео или звука.",
                   "asr_failed": "Сбой локального распознавания."}
        print("Подготовка прервана. Не открывайте pending.",
              reasons.get(str(exc), str(exc)) if isinstance(exc, IntakeError)
              else "Проверьте файлы, свободное место, Python и программы.")
        raise SystemExit(2)

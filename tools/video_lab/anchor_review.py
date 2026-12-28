"""Local post-review navigation. Same intake limits as clip_timing.decode."""
import argparse
import errno
from fractions import Fraction
import hashlib
from contextlib import contextmanager
from pathlib import Path
import tempfile
import json
import subprocess
import sys

import clip_timing as timing
import media
from anchor_trace import trace


MESSAGES = {
    "video_bounds": media.VIDEO_BOUNDS_ERROR,
    "input": "Проверьте доступ к локальному файлу MP4.",
    "numpy": "Для сравнения нужен NumPy.",
    "temporary": "Проверьте локальную временную папку и права на запись и удаление.",
    "disk": "Недостаточно места для временных данных.",
    "changed": "Не удалось подтвердить неизменность файла или копии. Повторите на стабильном оригинале.",
    "intake": "Не удалось проверить контейнер, дорожки или средства FFmpeg.",
    "decode": "Не удалось сверить время или декодировать потоки.",
    "tracks": "Нужны видео и одна моно- или стереодорожка.",
    "clock": "Не подтверждена шкала MP4. В том числе не поддерживаются фрагментированные файлы.",
    "gap": "При чтении найден разрыв временных меток. Сверьте картинку и звук.",
    "warnings": "Предупреждения при чтении не позволяют сравнивать кадры.",
    "size": "Не удалось проверить размер кадра. Нужны чётные стороны и до 3840×2160 точек по площади.",
    "limit": "Предел пилота — конец шкалы до 60 с и до 1800 кадров. Проверьте также заявленное время и смещение начала.",
    "interrupted": "Проверка прервана.",
    "insufficient": "Нужны минимум два соседних кадра и большая сторона от 64 пикселей.",
    "timeout": "Истекло время обработки. Проверьте нагрузку на компьютер.",
    "lines": "Не удалось проверить переходы между соседними кадрами.",
    "trace": "Не удалось дочитать кадры или сверить их с опорой.",
    "memory": "Не хватило оперативной памяти.",
}


def failure(stage, exc=None):
    # Only public codes and fixed text. Never echo paths, tool messages or commands.
    code = stage
    if isinstance(exc, MemoryError):
        code = "memory"
    elif isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)):
        code = "timeout"
    elif isinstance(exc, OSError) and exc.errno == errno.ENOSPC:
        code = "disk"
    elif isinstance(exc, media.IntakeError):
        code = {"Не проверено время MP4": "clock",
                "Нужны видео и одна моно- или стереодорожка": "tracks",
                "Разрыв звука": "gap", "timestamp_gap": "gap",
                "Есть дополнительные предупреждения при чтении": "warnings",
                media.VIDEO_BOUNDS_ERROR: "video_bounds",
                "declared_limit": "limit", "input": "input", "insufficient_data": "insufficient",
                "timeout": "timeout", "source_mismatch": "changed",
                "source_changed": "changed", "size_limit": "size",
                "Пилот до 60 с и 1800 кадров на файл": "limit"}.get(str(exc), stage)
        if stage == "decode" and str(exc).startswith("Не проверено время MP4."):
            code = "clock"
    return dict(state="unavailable", stage=stage, reason=code,
                note=MESSAGES[code] + " Сравнение не выполнено. Откройте оригинал.")


@contextmanager
def workspace(root):
    directory = tempfile.TemporaryDirectory(prefix="enot-", dir=str(root))
    try:
        yield Path(directory.name)
    except BaseException as original:
        try:
            directory.cleanup()
        except OSError:
            original.cleanup_failed = True
        raise
    else:
        directory.cleanup()


def read_original(path, length, dst=None):
    # Bound every read, including hashing a recording that is still growing.
    digest = hashlib.sha256()
    try:
        with path.open("rb") as src:
            while length:
                block = src.read(min(length, 1024 * 1024))
                if not block:
                    raise media.IntakeError("source_changed")
                if dst is not None:
                    try:
                        if dst.write(block) != len(block):
                            raise media.IntakeError("short_write")
                    except OSError as exc:
                        if exc.errno == errno.ENOSPC or isinstance(exc, TimeoutError):
                            raise
                        raise media.IntakeError("short_write") from exc
                digest.update(block)
                length -= len(block)
            if src.read(1):
                raise media.IntakeError("source_changed")
    except OSError as exc:
        if exc.errno == errno.ENOSPC or isinstance(exc, TimeoutError):
            raise
        raise media.IntakeError("input") from exc
    return digest.hexdigest()


def clock_review(info, decoded):
    """Distinguish probe observations (including unknowns) from MP4 samples."""
    intake = {key: info[key] for key in ("flags", "timestamps", "audio_minus_video_s",
                                         "audio_end_minus_video_s", "edit_clock")}
    intake["streams"] = [
        {k: track[k] for k in ("kind", "first_pts_s", "last_end_s", "flags")}
        for track in info["streams"]]
    bounds = decoded.video_bounds
    durations = sorted(end - start for start, end in bounds)
    typical = durations[(len(durations) - 1) // 2]
    short = typical * Fraction(3, 2)
    long = min(1, typical * 3)
    holds = []
    for i, (start, end) in enumerate(bounds):
        duration = end - start
        if duration > long or duration > short:
            holds.append(dict(frame=i, first_s=float(start), end_s=float(end),
                              flag="possible_video_hold" if duration > long
                              else "possible_short_hold"))
    audio = decoded.audio_begin
    audio_end = audio + Fraction(decoded.samples, decoded.rate)
    first, last = bounds[0][0], bounds[-1][1]
    return dict(intake=intake,
                mp4=dict(video_s=[float(first), float(last)],
                         audio_s=[float(audio), float(audio_end)],
                         audio_edit=decoded.audio_edit,
                         audio_minus_video_s=float(audio - first),
                         audio_end_minus_video_s=float(audio_end - last)),
                stretch_threshold_s=float(short), hold_threshold_s=float(long), holds=holds,
                note=media.audio_tail_note(decoded.audio_edit) +
                     "Приём и шкала MP4 показаны отдельно. null — неизвестно. "
                     "Разности в секундах, звук минус видео. Проверьте начало и конец "
                     "обеих дорожек, включая звук вне картинки. Отметки долгого показа "
                     "не доказывают потери. Отсутствие отметок не подтверждает полноту.")


def frame_coverage(info, decoded, clock):
    video = next(t for t in info["streams"] if t["kind"] == "video")
    declared = video["declared_frames"]
    count = len(decoded.frames)
    edit = decoded.video_edit
    notes = []
    if declared is None:
        notes.append("Заявленное число кадров неизвестно.")
    elif declared != count:
        notes.append(f"Кадров по данным файла — {declared}, декодировано — {count}.")
    if edit["stored_samples"] != count:
        notes.append(f'За пределами разбора осталось кадров в начале {edit["excluded_start"]}, '
                     f'в конце {edit["excluded_end"]}.')
    if edit["excluded_start_overlap_s"]:
        notes.append("Пропущенный кадр пересекает начало монтажа "
                     f'на {1000*edit["excluded_start_overlap_s"]:.9g} мс. Сверьте начало оригинала.')
    if edit["last_overrun_s"]:
        notes.append("Последний интервал выходит за границу монтажа. Сверьте конец оригинала.")
    if "mp4_clock_shift" in info["flags"]:
        notes.append("Временные метки при чтении сдвинуты относительно MP4.")
    probe_hold = bool({"possible_short_hold", "possible_video_hold"}.intersection(video["flags"]))
    if probe_hold != bool(clock["holds"]):
        notes.append("Приём и таблица MP4 расходятся в оценке долгого показа.")
    return dict(declared_frames=declared, decoded_frames=count, **edit,
                state="review" if notes else "counts_match",
                note=" ".join(notes + ["Сверены только декодированные кадры. "
                                      "Совпадение чисел не доказывает полноту урока."]))


def review(name):
    stage = "input"
    try:
        path = media.local_path(name)
        if timing.np is None:
            return failure("numpy")
        if path.suffix.lower() != ".mp4":
            raise ValueError("format or dependency")
        length = path.stat().st_size
        digest = read_original(path, length)
        # All tools reopen by name. Keep the same independent bytes across passes.
        stage = "temporary"
        temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
        if str(temp_root).replace(chr(92), "/").startswith("//"):
            raise ValueError("network temp")
        with workspace(temp_root) as tmp:
            snapshot = tmp / "input.mp4"
            with snapshot.open("xb") as dst:
                if read_original(path, length, dst) != digest:
                    raise media.IntakeError("source_changed")
            stage = "intake"
            info = media.inspect_media(snapshot, expected_sha256=digest, timeout=120,
                                       max_end_s=timing.LIMIT)
            stage = "decode"
            try:
                decoded = timing.decode(snapshot, info)
            except media.IntakeError as exc:
                if (str(exc) == "Есть дополнительные предупреждения при чтении"
                        and "timestamp_gap" in info["flags"]):
                    raise media.IntakeError("timestamp_gap") from exc
                raise
            bounds = decoded.video_bounds
            clock = clock_review(info, decoded)
            coverage = frame_coverage(info, decoded, clock)
            del decoded
            stage = "size"
            size = timing.detail_size(snapshot)
            stage = "lines"
            source = timing.source_lines(snapshot, bounds, strict=True)
            if source["state"] != "local_only":
                raise media.IntakeError(source.get("reason", "source pass"))
            stage = "trace"
            with timing.detail_reader(snapshot, size, len(bounds)) as read:
                result = trace(bounds, source, read, size, timing.segment_hints,
                               holds=clock["holds"])
            rows = result["rows"]
            if (len(rows) != coverage["decoded_frames"]
                    or any(row["frame"] != i for i, row in enumerate(rows))):
                raise ValueError("frame rows")
            coverage["rows"] = len(rows)
            stage = "changed"
            if media.fingerprint(snapshot) != digest:
                raise ValueError("copy changed")
            stage = "temporary"
        stage = "changed"
        if not path.is_file() or digest != read_original(path, length):
            raise ValueError("source changed")
        return dict(state="local_only", sha256=digest, size=size,
                    source_lines=source, anchor_trace=result, timing=clock,
                    coverage=coverage,
                    note=coverage["note"] + " Отрезки по яркости, изменения по YUV420p. Номера кадров от нуля. "
                         "Координаты даны до поворота. Звук не оценён. "
                         "Список отличий не заменяет просмотр и прослушивание.")
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, RuntimeError,
            MemoryError, subprocess.SubprocessError) as exc:
        result = failure(stage, exc)
        if getattr(exc, "cleanup_failed", False):
            result["note"] += " Возможно, временная копия осталась на диске."
        return result


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("arguments")


def main():
    parser = SafeParser(prog="anchor_review.py", allow_abbrev=False,
                        description='Укажите путь в кавычках. После двух разборов. '
                                    'При аварийном выходе в TEMP может остаться копия.')
    parser.add_argument("original")
    try:
        report = review(parser.parse_args().original)
    except ValueError:
        report = failure("input")
    except KeyboardInterrupt:
        report = failure("interrupted")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    return int(report["state"] != "local_only")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None

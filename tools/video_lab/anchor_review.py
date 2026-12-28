"""Local post-review navigation. Same intake limits as clip_timing.decode."""
import argparse
import errno
from pathlib import Path
import tempfile
import json
import subprocess
import sys

import clip_timing as timing
import media
from anchor_trace import trace


MESSAGES = {
    "input": "Проверьте доступ к локальному файлу MP4.",
    "numpy": "Для сравнения нужен NumPy.",
    "temporary": "Проверьте локальную временную папку и права на запись и удаление.",
    "disk": "Недостаточно места для временных данных.",
    "changed": "Не удалось подтвердить неизменность файла или копии. Повторите на стабильном оригинале.",
    "intake": "Не удалось проверить контейнер, дорожки или средства FFmpeg.",
    "decode": "Не удалось сверить время или декодировать потоки. Нужны видео и одна моно- или стереодорожка.",
    "size": "Не удалось проверить размер кадра. Нужны чётные стороны и до 3840×2160 точек по площади.",
    "limit": "Предел пилота 60 секунд и 1800 кадров.",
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
        code = {"timeout": "timeout", "source_mismatch": "changed",
                "source_changed": "changed", "size_limit": "size",
                "Пилот до 60 с и 1800 кадров на файл": "limit"}.get(str(exc), stage)
    return dict(state="unavailable", stage=stage, reason=code,
                note=MESSAGES[code] + " Сравнение не выполнено. Откройте оригинал.")


def review(name):
    stage = "input"
    try:
        path = media.local_path(name)
        if timing.np is None:
            return failure("numpy")
        if path.suffix.lower() != ".mp4":
            raise ValueError("format or dependency")
        digest = media.fingerprint(path)
        # All tools reopen by name. Keep the same independent bytes across passes.
        stage = "temporary"
        temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
        if str(temp_root).replace(chr(92), "/").startswith("//"):
            raise ValueError("network temp")
        with tempfile.TemporaryDirectory(prefix="enot-", dir=str(temp_root)) as tmp:
            snapshot = Path(tmp) / "input.mp4"
            with path.open("rb") as src, snapshot.open("xb") as dst:
                remaining = path.stat().st_size
                while remaining:
                    block = src.read(min(remaining, 1024 * 1024))
                    if not block or dst.write(block) != len(block):
                        raise ValueError("short copy")
                    remaining -= len(block)
                if src.read(1):
                    raise ValueError("source grew")
            stage = "intake"
            info = media.inspect_media(snapshot, expected_sha256=digest, timeout=120)
            stage = "decode"
            bounds = timing.decode(snapshot, info).video_bounds
            stage = "size"
            size = timing.detail_size(snapshot)
            stage = "lines"
            source = timing.source_lines(snapshot, bounds)
            if source["state"] != "local_only":
                raise media.IntakeError(source.get("reason", "source pass"))
            stage = "trace"
            with timing.detail_reader(snapshot, size, len(bounds)) as read:
                result = trace(bounds, source, read, size, timing.segment_hints)
            stage = "changed"
            if media.fingerprint(snapshot) != digest:
                raise ValueError("copy changed")
            stage = "temporary"
        stage = "changed"
        if digest != media.fingerprint(path):
            raise ValueError("source changed")
        return dict(state="local_only", sha256=digest, size=size,
                    source_lines=source, anchor_trace=result,
                    note="Отрезки по яркости, изменения по YUV420p. Номера кадров от нуля. "
                         "Координаты даны до поворота. Звук не оценён. "
                         "Список отличий не заменяет просмотр и прослушивание.")
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, RuntimeError,
            MemoryError, subprocess.SubprocessError) as exc:
        return failure(stage, exc)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="После двух разборов. Оригинал только для чтения. Нужна временная локальная копия.")
    parser.add_argument("original")
    args = parser.parse_args()
    report = review(args.original)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    json.dump(report, sys.stdout, ensure_ascii=False, allow_nan=False)
    print()
    raise SystemExit(int(report["state"] != "local_only"))


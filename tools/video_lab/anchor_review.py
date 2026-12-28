"""Local post-review navigation. Same intake limits as clip_timing.decode."""
import argparse
from pathlib import Path
import tempfile
import json
import subprocess
import sys

import clip_timing as timing
import media
from anchor_trace import trace


def review(name):
    try:
        path = media.local_path(name)
        if path.suffix.lower() != ".mp4" or timing.np is None:
            raise ValueError("format or dependency")
        digest = media.fingerprint(path)
        # All tools reopen by name. Keep the same independent bytes across passes.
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
            info = media.inspect_media(snapshot, expected_sha256=digest, timeout=120)
            bounds = timing.decode(snapshot, info).video_bounds
            size = timing.detail_size(snapshot)
            source = timing.source_lines(snapshot, bounds)
            if source["state"] != "local_only":
                raise ValueError("source pass")
            with timing.detail_reader(snapshot, size, len(bounds)) as read:
                result = trace(bounds, source, read, size, timing.segment_hints)
            if media.fingerprint(snapshot) != digest:
                raise ValueError("copy changed")
        if digest != media.fingerprint(path):
            raise ValueError("source changed")
        return dict(state="local_only", sha256=digest, size=size,
                    source_lines=source, anchor_trace=result,
                    note="Отрезки по яркости, изменения по YUV420p. Номера кадров от нуля. "
                         "Координаты даны до поворота. Звук не оценён. "
                         "Список отличий не заменяет просмотр и прослушивание.")
    except (OSError, ValueError, ArithmeticError, LookupError, TypeError, RuntimeError,
            MemoryError, subprocess.SubprocessError):
        return dict(state="unavailable",
                    note="Сравнение недоступно. Проверьте неизменность файла, "
                         "время дорожек, формат MP4, NumPy и FFmpeg. "
                         "Предел пилота 60 секунд и 1800 кадров. Откройте оригинал.")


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


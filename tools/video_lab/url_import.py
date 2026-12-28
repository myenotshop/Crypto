"""Opt-in import of an authorised, non-live YouTube video into a local folder."""
from __future__ import annotations
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit

from media import IntakeError, fingerprint

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")
HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
MIB = 1024**2


def canonical_youtube(value: str) -> str:
    try:
        parts = urlsplit(value.strip())
        if (parts.scheme.lower() != "https" or parts.hostname not in HOSTS
                or parts.username is not None or parts.password is not None
                or parts.port is not None or any(c.isspace() for c in value.strip())):
            raise ValueError
        path = parts.path.split("/")
        if parts.hostname == "youtu.be" and len(path) == 2:
            vid = path[1]
        elif parts.path == "/watch":
            ids = parse_qs(parts.query).get("v", [])
            if len(ids) != 1:
                raise ValueError
            vid = ids[0]
        elif len(path) == 3 and path[1] in ("shorts", "live"):
            vid = path[2]
        else:
            raise ValueError
        if not VIDEO_ID.fullmatch(vid):
            raise ValueError
        return "https://www.youtube.com/watch?v=" + vid
    except (TypeError, ValueError, AttributeError):
        raise IntakeError("Нужна HTTPS-ссылка на одно видео YouTube (не плейлист).") from None


def resolve_downloader():
    # We never install or update executables automatically or import a user-selected EXE.
    exe = shutil.which("yt-dlp.exe" if os.name == "nt" else "yt-dlp")
    if exe:
        return [str(Path(exe).resolve())]
    if importlib.util.find_spec("yt_dlp") is not None:
        return [sys.executable, "-E", "-P", "-m", "yt_dlp"]
    raise IntakeError("Импорт по ссылке требует доверенной установки yt-dlp. "
                      "Инструкция: https://github.com/yt-dlp/yt-dlp#installation")


def command_args(exe, url, output, limit):
    return [*exe, "--ignore-config", "--no-plugin-dirs", "--no-cookies",
            "--no-cookies-from-browser", "--no-playlist", "--abort-on-error",
            "--abort-on-unavailable-fragments", "--no-overwrites", "--no-mtime",
            "--match-filter", "!is_live", "--max-filesize", str(limit),
            "--format", "bv*+ba/b", "--merge-output-format", "mp4/webm",
            "--output", str(output / "source.%(ext)s"), "--", url]


def download(url, home, *, execute=subprocess.run, downloader=resolve_downloader):
    url = canonical_youtube(url)
    home = Path(home).resolve(strict=True)
    parent = home / "EnotVideoImports"
    parent.mkdir(exist_ok=True)
    if (parent.is_symlink() or parent.is_junction() or parent.resolve().parent != home):
        raise IntakeError("Проверьте локальную папку EnotVideoImports.")
    exe = downloader()
    free = shutil.disk_usage(parent).free
    # Allow for streams, merging, two review copies and some derived artifacts.
    limit = (free - 1024*MIB) // 5
    if limit < 16*MIB:
        raise IntakeError("Недостаточно свободного места для загрузки и двух копий.")
    work = Path(tempfile.mkdtemp(dir=parent, prefix="import-"))
    print("Загрузка одной записи. Файлы остаются в", work, flush=True)
    print("Платформенная копия: исходное качество и все языковые дорожки не гарантированы.", flush=True)
    try:
        execute(command_args(exe, url, work, limit), cwd=work,
                check=True, timeout=7200, shell=False)
    except (subprocess.SubprocessError, OSError) as error:
        raise IntakeError("Загрузка не завершилась. Проверьте доступность видео, "
                          "интернет и yt-dlp. Неполные файлы не открывайте: " + str(work)) from error
    files = [p for p in work.iterdir() if p.name in ("source.mp4", "source.webm")]
    if (len(files) != 1 or any(p.name not in ("source.mp4", "source.webm") for p in work.iterdir())
            or files[0].is_symlink() or not files[0].is_file()
            or files[0].stat().st_nlink != 1 or files[0].stat().st_size == 0):
        raise IntakeError("Не получен один целый MP4/WebM. Неполный импорт: " + str(work))
    movie = files[0]
    if shutil.disk_usage(parent).free <= 2 * movie.stat().st_size:
        raise IntakeError("Загрузка есть, но для двух копий не хватает места: " + str(movie))
    metadata = {"source_kind": "youtube_platform_copy", "url": url,
                "name": movie.name, "bytes": movie.stat().st_size,
                "sha256": fingerprint(movie),
                "original_bytes_verified": False,
                "all_audio_tracks_verified": False,
                "note": "Платформенная копия не доказывает полноту оригинала. "
                        "Дополнительные языки и метаданные могут отсутствовать."}
    (work/"source.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+"\n",
                                    encoding="utf8")
    return movie

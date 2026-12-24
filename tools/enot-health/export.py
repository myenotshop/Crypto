"""Обезличенная сводка здоровья EnotFlow из локального health.json. Только стандартная библиотека.
Без сети, git, входа на сервер и расписания: читает один файл, пишет один файл.

  python -I export.py health.json summary.json     сделать сводку
  python -I export.py --verify summary.json        проверить полученную сводку и её возраст на сейчас

Код 0: данные свежие и здоровы. 1: сводка верна, но есть проблема. 2: сводку сделать или принять нельзя.
В сводке только числа из SUMMARY, null означает «неизвестно». Имена серий, пути, адреса и тексты не попадают.
"""
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import time

VERSION = 1
MAX_AGE = 35 * 60          # watch.py работает раз в 15 минут: два запуска и запас
CLOCK_SKEW = 120           # допустимая разница часов
LIMIT = 64 * 1024
MIB = 1024 ** 2
NO_DATA = 10 ** 9          # check.py для пустой серии считает возраст от 1970 года
# Те же границы, что в tools/enot-flow/check.py
TRADE, OI, FREE_MIB, BACKUP = 180, 100, 7 * 1024, 93600

SUMMARY = ("version", "checked_at", "exported_at", "ok", "stale", "unknown", "trade_series", "trade_late", "trade_age_max_s",
           "oi_series", "oi_late", "oi_age_max_s", "oi_errors", "gaps", "gap_ids", "free_mib", "db_mib", "backup_age_s")
REQUIRED = ("version", "checked_at", "exported_at", "ok", "stale", "unknown")


class Refused(Exception):
    """Текст всегда постоянный: содержимое файла и пути в сообщения не попадают."""


def number(x, top=2 ** 53):
    return x if type(x) is int and 0 <= x <= top else None


def load(path):
    try:
        with open(path, "rb") as f:
            a = os.fstat(f.fileno())
            raw = f.read(LIMIT + 1)
            b = os.fstat(f.fileno())
    except OSError:
        raise Refused("файл недоступен") from None
    if len(raw) > LIMIT:
        raise Refused("файл слишком большой")
    if (a.st_mtime_ns, a.st_size) != (b.st_mtime_ns, b.st_size) or len(raw) != b.st_size:
        raise Refused("файл меняется во время чтения")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise Refused("файл не разобран") from None
    if type(data) is not dict:
        raise Refused("файл не разобран")
    return data, int(a.st_mtime)


def series(values, size, limit):
    """Число серий с данными, число опоздавших и пустых, наибольший возраст. Неверный список неизвестен целиком."""
    if type(values) is not list or len(values) != size or any(number(v) is None for v in values):
        return None, None, None
    live = [v for v in values if v < NO_DATA]
    return len(live), sum(v >= limit for v in values), max(live, default=None)


def judge(s, now):
    """Пересчитать выводы из чисел. Готовому ok в файле не верим."""
    s["stale"] = int(not -CLOCK_SKEW <= now - s["checked_at"] <= MAX_AGE)
    s["unknown"] = sum(s[k] is None for k in SUMMARY if k not in REQUIRED)
    s["ok"] = int(not s["stale"] and not s["unknown"] and s["trade_series"] == 12 and not s["trade_late"] and s["oi_series"] == 6
                  and not s["oi_late"] and not s["oi_errors"] and not s["gaps"] and s["free_mib"] >= FREE_MIB and s["backup_age_s"] < BACKUP)
    return s


def build(data, checked_at, now):
    if checked_at - now > CLOCK_SKEW:
        raise Refused("время файла в будущем")
    s = dict.fromkeys(SUMMARY)
    s.update(version=VERSION, checked_at=checked_at, exported_at=now)
    s["trade_series"], s["trade_late"], s["trade_age_max_s"] = series(data.get("trade_age_s"), 12, TRADE)
    s["oi_series"], s["oi_late"], s["oi_age_max_s"] = series(data.get("oi_age_s"), 6, OI)
    s["oi_errors"] = number(data.get("oi_errors"), 6)
    gaps = data.get("gaps")
    if type(gaps) is list and len(gaps) == 2 and None not in map(number, gaps):
        s["gaps"], s["gap_ids"] = gaps
    for name, source in (("free_mib", "free_bytes"), ("db_mib", "db_bytes")):
        value = number(data.get(source))
        s[name] = None if value is None else value // MIB
    s["backup_age_s"] = number(data.get("backup_age_s"))
    return judge(s, now)


def accept(data, now):
    """Чужая или испорченная сводка не принимается: набор полей точный, значения только целые."""
    if set(data) != set(SUMMARY) or data["version"] != VERSION:
        raise Refused("состав полей не совпадает")
    if any(number(v) is None and not (v is None and k not in REQUIRED) for k, v in data.items()):
        raise Refused("недопустимое значение")
    if data["checked_at"] - now > CLOCK_SKEW or data["exported_at"] - now > CLOCK_SKEW:
        raise Refused("время в будущем")
    return judge(dict(data), now)


def write(path, s):
    text = json.dumps(s, indent=1) + "\n"
    fd, tmp = tempfile.mkstemp(dir=Path(path).resolve().parent, prefix=".enot-")
    try:
        with os.fdopen(fd, "w", encoding="ascii", newline="\n") as f:
            f.write(text); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def main(args, now=None):
    now = math.floor(time.time()) if now is None else now
    try:
        if len(args) == 2 and args[0] == "--verify":
            s = accept(load(args[1])[0], now)
        elif len(args) == 2:
            if Path(args[0]).resolve() == Path(args[1]).resolve():
                raise Refused("исходный файл нельзя заменять")
            data, checked_at = load(args[0])
            s = build(data, checked_at, now)
            try:
                write(args[1], s)
            except OSError:
                raise Refused("сводку не удалось записать") from None
        else:
            raise Refused("нужны два аргумента, см. начало файла")
    except Refused as e:
        print("Сводки нет:", e, file=sys.stderr)
        return 2
    print(json.dumps(s))
    return int(not s["ok"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

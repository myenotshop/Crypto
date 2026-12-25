"""Обезличенная сводка состояния enot-paper из ответа remote.info(). Только стандартная библиотека.
Без сети, git, SSH и расписания: читает локальные файлы, пишет локальные файлы.

  python -I health.py --make info.json base.json summary.json   сделать сводку сразу после получения ответа
  python -I health.py --verify summary.json                     проверить полученную сводку на сейчас

info.json: ответ status. Если связи не было, передать несуществующий путь: это тоже наблюдение.
base.json: последнее пригодное наблюдение, модуль ведёт его сам. При первом запуске файла нет.
Код 0: всё доказуемое в порядке. 1: тревога. 2: принять нельзя. 3: тревоги нет, но и подтверждения нет.
В сводке только числа из FIELDS, null означает «неизвестно». Тикеры, цены, решение и позиции не читаются в неё.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import time

VERSION = 1
FRESH = 150          # та же граница, что в window.py: проход раз в минуту и до 55 с работы
CLOCK = 120          # допустимая разница часов сервера и получателя
SILENT = 35 * 60     # сводка раз в 15 минут: два запуска и запас, как в enot-health
MAX_PAIRS = 24       # 12 + 6 + 5 и сопровождаемая пара в paper.basket() и tick()
MIN_PAIRS = 12       # меньше бывает, только если в списке рынка меньше 12 пар
LIMIT = 64 * 1024

BITS = ("reached", "answer", "timer", "enabled", "flow", "success", "refused")
COUNTS = ("server_at", "scan_at", "recorded_at", "checked", "total", "closed", "gaps")
CHANGES = ("since_s", "minutes_new", "closed_new", "gaps_new")                # к base, null без base
DERIVED = ("age_server_s", "age_receiver_s", "clock_s", "minutes_unproven", "unknown", "alarm", "ok")
FIELDS = ("version", "received_at") + BITS + COUNTS + CHANGES + DERIVED
# flow остаётся справочным: за сборщик отвечает своя сводка
NEEDED = ("timer", "enabled", "success", "refused") + COUNTS


class Refused(Exception):
    """Текст всегда постоянный: содержимое файлов и пути в сообщения не попадают."""


def number(x, top=2 ** 53):
    return x if type(x) is int and 0 <= x <= top else None


def bit(x):
    return int(x) if type(x) is bool else None


def minus(a, b):
    return None if a is None or b is None else a - b


def read_info(info, s):
    """Переносит только разрешённое. Непонятное значение становится null, а не нулём."""
    s["timer"], s["enabled"], s["flow"] = (bit(info.get(k)) for k in ("timer", "enabled", "flow"))
    result = info.get("result")
    s["success"] = int(result == "success") if type(result) is str and result else None
    now = number(info.get("now"))
    s["server_at"] = None if now is None else now // 1000
    x = info.get("latest")
    if type(x) is not dict:
        return
    last = x.get("last")
    if type(last) is list and len(last) == 3:
        t, seen = number(last[0]), number(last[1])
        if t and seen and t % 60000 == 0 and seen >= t:
            s["scan_at"], s["recorded_at"] = t // 1000, seen // 1000
        if last[2] in ("partial", "stale", "plan", "hold", "skip"):
            s["refused"] = int(last[2] in ("partial", "stale"))
    checked, total = number(x.get("checked")), number(x.get("total"), MAX_PAIRS)
    if None not in (checked, total) and checked <= total:
        s["checked"], s["total"] = checked, total
    counts = x.get("counts")
    # Служба не пишет нулевые статусы, поэтому отсутствие ключа означает ноль
    if type(counts) is dict and set(counts) <= {"planned", "entered", "closed", "gap"} and None not in map(number, counts.values()):
        s["closed"], s["gaps"] = counts.get("closed", 0), counts.get("gap", 0)


def reasons(s):
    """Постоянные коды: тревоги и отдельно то, что ещё не подтверждено."""
    if not s["reached"]:
        return ["NO_CONNECTION"], []
    if not s["answer"]:
        return ["SERVER_ERROR"], []
    bad, wait = [], []

    def alarm(code, condition):
        if condition:
            bad.append(code)

    alarm("UNKNOWN", s["unknown"])
    alarm("TIMER_OFF", s["timer"] == 0)
    alarm("AUTOSTART_OFF", s["enabled"] == 0)
    alarm("STEP_FAILED", s["success"] == 0)
    alarm("STALE_SERVER", s["age_server_s"] is not None and not 0 <= s["age_server_s"] < FRESH)
    alarm("STALE_RECEIVER", s["age_receiver_s"] is not None and not -CLOCK <= s["age_receiver_s"] < FRESH + CLOCK)
    alarm("CLOCK", s["clock_s"] is not None and abs(s["clock_s"]) > CLOCK)
    # hold в paper.record() важнее partial и stale, поэтому проверяются сами числа
    alarm("LATE", s["scan_at"] is not None and s["recorded_at"] - s["scan_at"] >= 60)
    alarm("PARTIAL", s["refused"] == 1 or s["total"] is not None and (not s["total"] or s["checked"] * 5 < s["total"] * 4))
    alarm("THIN", s["total"] is not None and s["total"] < MIN_PAIRS)
    alarm("ROLLBACK", any(s[k] is not None and s[k] < 0 for k in CHANGES))
    alarm("STUCK", s["minutes_new"] == 0 and s["since_s"] is not None and s["since_s"] >= FRESH)
    alarm("NEW_GAP", s["gaps_new"] is not None and s["gaps_new"] > 0)
    if s["since_s"] is None:
        wait.append("FIRST")
    elif s["minutes_new"] == 0 and s["since_s"] < FRESH:
        wait.append("NOT_MOVED_YET")
    if s["total"] is not None and s["checked"] < s["total"]:
        wait.append("INCOMPLETE")
    return bad, wait


def judge(s):
    """Все выводы только из чисел сводки. Готовым ok и alarm в файле не верим."""
    s["age_server_s"] = minus(s["server_at"], s["recorded_at"])
    s["age_receiver_s"] = minus(s["received_at"], s["recorded_at"])
    s["clock_s"] = minus(s["server_at"], s["received_at"])
    s["minutes_unproven"] = None if s["minutes_new"] is None else max(0, s["minutes_new"] - 1)
    s["unknown"] = sum(s[k] is None for k in NEEDED)
    bad, wait = reasons(s)
    s["alarm"], s["ok"] = int(bool(bad)), int(not bad and not wait)
    return s


def build(info, base, received_at):
    """info=None означает, что ответа не было. base: прошлая сводка, отобранная keep()."""
    s = dict.fromkeys(FIELDS)
    s.update(version=VERSION, received_at=received_at, reached=int(info is not None), answer=0)
    if type(info) is dict and "error" not in info:
        s["answer"] = 1
        read_info(info, s)
        if base is not None:
            base = accept(base)
            s["since_s"] = minus(s["server_at"], base["server_at"])
            seconds = minus(s["scan_at"], base["scan_at"])
            s["minutes_new"] = None if seconds is None else seconds // 60
            s["closed_new"] = minus(s["closed"], base["closed"])
            s["gaps_new"] = minus(s["gaps"], base["gaps"])
    return judge(s)


def keep(base, s):
    """Точка сравнения не сдвигается сбоем, неполным ответом и откатом, иначе следующая сводка скрыла бы их."""
    # Повторный опрос прежней минуты не продлевает её срок свежести.
    if base is not None and s["minutes_new"] == 0:
        return base
    if s["answer"] != 1 or any(s[k] is None for k in COUNTS) or any(s[k] is not None and s[k] < 0 for k in CHANGES):
        return base
    return s


def accept(s):
    """Чужая или испорченная сводка не принимается: точный набор полей, только целые и null."""
    if type(s) is not dict or set(s) != set(FIELDS) or type(s["version"]) is not int or s["version"] != VERSION:
        raise Refused("состав полей не совпадает")
    s = dict(s)
    signed = CHANGES + DERIVED
    if any(v is not None and number(abs(v) if k in signed and type(v) is int else v, 1 if k in BITS else 2 ** 53) is None
           for k, v in s.items()):
        raise Refused("недопустимое значение")
    pairs = [("scan_at", "recorded_at"), ("checked", "total"), ("closed", "gaps")]
    changes = [s[k] is None for k in CHANGES]
    if (None in (s["received_at"], s["reached"], s["answer"]) or s["answer"] > s["reached"]
            or any((s[a] is None) != (s[b] is None) for a, b in pairs)
            or not s["answer"] and any(s[k] is not None for k in BITS[2:] + COUNTS + CHANGES)
            or s["scan_at"] is not None and (s["scan_at"] % 60 or s["recorded_at"] < s["scan_at"])
            or s["total"] is not None and not s["checked"] <= s["total"] <= MAX_PAIRS
            or changes[0] != changes[1] and None not in (s["server_at"], s["scan_at"])):
        raise Refused("поля противоречат друг другу")
    return judge(s)


def review(s, now, seen=None):
    """Взгляд читателя. s=None: сводки нет. seen: прошлая прочитанная сводка.

    Молчание означает, что о симуляторе ничего не известно, а не что он остановлен.
    """
    if s is None:
        return dict(age_s=None, silent=1, new=None, alarm=1, ok=0)
    s = accept(s)
    age = now - s["received_at"]
    if age < -CLOCK:
        raise Refused("время в будущем")
    new = None if seen is None else int(s["received_at"] > accept(seen)["received_at"])
    back = seen is not None and s["received_at"] < seen["received_at"]
    silent = int(age > SILENT)
    return dict(age_s=age, silent=silent, new=new, alarm=int(silent or back or s["alarm"]), ok=int(not silent and not back and s["ok"]))


def load(path):
    try:
        with open(path, "rb") as f:
            raw = f.read(LIMIT + 1)
    except FileNotFoundError:
        return None
    except OSError:
        raise Refused("файл недоступен") from None
    if len(raw) > LIMIT:
        raise Refused("файл слишком большой")
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise Refused("файл не разобран") from None
    if type(data) is not dict:
        raise Refused("файл не разобран")
    return data


def write(path, s):
    fd, tmp = tempfile.mkstemp(dir=Path(path).resolve().parent, prefix=".enot-")
    try:
        with os.fdopen(fd, "w", encoding="ascii", newline="\n") as f:
            f.write(json.dumps(s, indent=1) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


def main(args, now=None):
    now = int(time.time()) if now is None else now
    try:
        if len(args) == 2 and args[0] == "--verify":
            s = load(args[1])
            view = review(s, now)
            codes = ["SILENT"] if view["silent"] else sum(reasons(accept(s)), [])
            print(json.dumps(dict(view, codes=codes)))
        elif len(args) == 4 and args[0] == "--make":
            if len({Path(p).resolve() for p in args[1:]}) != 3:
                raise Refused("нужны три разных файла")
            try:
                info = load(args[1])
            except Refused:
                info = {"error": "unreadable"}       # ответ пришёл, но непригоден: это тоже наблюдение
            base = load(args[2])
            view = build(info, base, now)
            try:
                # Сначала сводка: при сбое между записями сравнение повторится со старой точкой
                write(args[3], view)
                if keep(base, view) is view:
                    write(args[2], view)
            except OSError:
                raise Refused("сводку не удалось записать") from None
            print(json.dumps(dict(ok=view["ok"], alarm=view["alarm"], codes=sum(reasons(view), []))))
        else:
            raise Refused("неверные аргументы, см. начало файла")
    except Refused as e:
        print("Сводки нет:", e, file=sys.stderr)
        return 2
    return 1 if view["alarm"] else 0 if view["ok"] else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

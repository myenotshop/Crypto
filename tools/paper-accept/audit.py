#!/usr/bin/env python3
"""Независимая приёмка копии журнала виртуальных сделок. Только stdlib.

python3 -I audit.py COPY.db [--now MS] [--previous OLDER.db]
Код выхода: 0 нарушений нет, 1 есть нарушения, 2 копия не читается.
Исходный файл не открывается через SQLite: проверяется временный дубль.
--now: время снятия копии, мс UTC. --previous: более ранняя копия.
"""
import argparse
import hashlib
import json
import math
import re
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

M = 60_000
COST = 0.0007
TOL = 1e-9          # допуск на двоичную арифметику, процентные пункты
ROUND_TOL = 5.1e-5  # до 4 знаков после запятой: считаем округлением
SCHEMA = {
    "trades": [("t", "INTEGER", 1), ("symbol", "TEXT", 0), ("side", "INTEGER", 0),
               ("status", "TEXT", 0), ("entry", "REAL", 0), ("exit", "REAL", 0),
               ("net", "REAL", 0)],
    "scans": [("t", "INTEGER", 1), ("observed", "INTEGER", 0),
              ("decision", "TEXT", 0), ("details", "TEXT", 0)],
}
RANK = {"planned": 0, "entered": 1, "closed": 2, "gap": 2}
SYMBOL = re.compile(r"\w+USDT")
UNPROVABLE = [
    "план записан до входа: времени записи строки нет",
    "сделка была исполнима: нет bid/ask с метками на входе и выходе",
    "цены равны закрытиям М1 на t+2 и t+5: нет источника и меток цен",
    "когда именно позиция освободилась после closed или gap",
    "монета и сторона выбраны по правилу: details не имеет обязательного формата",
    "строки не удалены и не переписаны, если нет более ранней копии",
]


class Unreadable(Exception):
    pass


def integer(x):
    return isinstance(x, int) and not isinstance(x, bool)


def price(x):
    return isinstance(x, float) and math.isfinite(x) and x > 0


def net_of(side, entry, exit_):
    r = exit_ / entry
    return 100 * (side * (r - 1) - COST * (1 + r))


def parts(path):
    return [p for p in (path, Path(f"{path}-wal"), Path(f"{path}-journal")) if p.exists()]


def digest(path):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in parts(path)}


def load(path):
    """Вернуть (таблицы, предупреждения, ошибки схемы, sha256)."""
    path = Path(path)
    if not path.is_file():
        raise Unreadable(f"нет файла {path.name}")
    before, warn = digest(path), []
    with tempfile.TemporaryDirectory() as tmp:
        for p in parts(path):
            shutil.copyfile(p, Path(tmp) / p.name)
        if digest(path) != before or digest(Path(tmp) / path.name) != before:
            raise Unreadable("файл меняется во время чтения, нужна отдельная копия")
        copy = Path(tmp) / path.name
        head = copy.read_bytes()[:20]
        wal = Path(f"{copy}-wal")
        if head[:16] != b"SQLite format 3\0":
            raise Unreadable("это не база SQLite")
        if head[18] == 2 and not wal.exists():
            warn.append(("WAL_ABSENT", None, "режим WAL, файла -wal нет: проверить способ копирования"))
        if wal.exists() and wal.stat().st_size:
            raw = wal.read_bytes()
            page = int.from_bytes(raw[8:12], "big")
            if len(raw) < 32 or (len(raw) - 32) % (page + 24):
                warn.append(("WAL_TORN", None, "-wal обрезан, последние записи могли пропасть"))
        db = None
        try:
            db = sqlite3.connect(copy)
            bad = [r[0] for r in db.execute("PRAGMA integrity_check")]
            if bad != ["ok"]:
                raise Unreadable("integrity_check: " + "; ".join(map(str, bad[:3])))
            data, schema = {}, []
            for table, want in SCHEMA.items():
                got = [(r[1], r[2].upper(), r[5]) for r in db.execute(f"PRAGMA table_info({table})")]
                if not {c[0] for c in want} <= {c[0] for c in got}:
                    raise Unreadable(f"таблица {table}: нет нужных колонок")
                if not set(want) <= set(got) or sum(c[2] > 0 for c in got) != 1:
                    schema.append(("SCHEMA", None, f"{table}: типы или первичный ключ отличаются"))
                names = [c[0] for c in want]
                rows = db.execute(f"SELECT {','.join(names)} FROM {table}")
                data[table] = [dict(zip(names, r)) for r in rows]
        except (sqlite3.Error, UnicodeDecodeError) as e:
            raise Unreadable(f"SQLite: {e}") from None
        finally:
            if db is not None:
                db.close()
    return data, warn, schema, before


def index(rows, table, err):
    """Строки по t. Дубли и негодные метки не участвуют в дальнейших проверках."""
    out = {}
    for r in rows:
        t = r["t"]
        if not integer(t) or t <= 0 or t % M:
            err("TIME", t, f"{table}: t не на границе минуты")
        elif t in out:
            err("DUPLICATE", t, f"{table}: повтор t")
        else:
            out[t] = r
    return out


def check_values(t, r, err, warn):
    """Проверить строку сделки. True, если её можно учитывать в итогах."""
    status, side = r["status"], r["side"]
    entry, exit_, net = r["entry"], r["exit"], r["net"]
    ok = True

    def fail(code, text):
        nonlocal ok
        ok = False
        err(code, t, text)

    if not isinstance(r["symbol"], str) or not SYMBOL.fullmatch(r["symbol"]) or r["symbol"] == "BTCUSDT":
        fail("SYMBOL", "недопустимый символ")
    if not integer(side) or side not in (1, -1):
        fail("SIDE", "сторона не 1 и не -1")
    if status not in RANK:
        fail("STATUS", "неизвестный статус")
        return False
    need = {"planned": (0, 0, 0), "entered": (1, 0, 0), "closed": (1, 1, 1), "gap": (None, 0, 0)}[status]
    for name, value, want in zip(("entry", "exit", "net"), (entry, exit_, net), need):
        if want == 1 and value is None:
            fail("PARTIAL", f"{status}: нет {name}")
        elif want == 0 and value is not None:
            fail("UNEXPECTED_VALUE", f"{status}: лишнее значение {name}")
        elif value is not None and not (price(value) if name != "net" else
                                        isinstance(value, float) and math.isfinite(value)):
            fail("VALUE", f"{name} не является допустимым числом")
    if ok and status == "closed":
        want = net_of(side, entry, exit_)
        diff = abs(net - want)
        if diff > TOL:
            if abs(net - net_of(-side, entry, exit_)) <= ROUND_TOL < diff:
                fail("NET_OPPOSITE_SIDE", "net посчитан для противоположной стороны")
            elif diff <= ROUND_TOL:
                warn("NET_ROUNDED", t, f"net округлён, расхождение {diff:.2g} п.п.")
            else:
                fail("NET", f"net {net:.8f}, по формуле {want:.8f}")
    return ok


def check_details(t, r, scan, err):
    """Необязательный JSON в details: symbol, side, drift. Вернуть True, если сверка была."""
    try:
        d = json.loads(scan["details"])
    except (TypeError, ValueError, RecursionError):
        return False
    if not isinstance(d, dict) or not {"symbol", "side"} <= d.keys():
        return False
    if d["symbol"] != r["symbol"] or d["side"] != r["side"]:
        err("PLAN_MISMATCH", t, "символ или сторона отличаются от записи среза")
    drift = d.get("drift")
    if isinstance(drift, (int, float)) and integer(r["side"]) and drift * r["side"] <= 0:
        err("DIRECTION", t, "сторона против знака drift в срезе")
    return True


def compare(old, new, err):
    """Ранняя копия против поздней: журнал только дополняется."""
    ot, nt = ({r["t"]: r for r in d["trades"]} for d in (old, new))
    os_, ns = ({r["t"]: r for r in d["scans"]} for d in (old, new))
    for t, a in ot.items():
        b = nt.get(t)
        if b is None:
            err("HISTORY_LOST", t, "сделка исчезла")
            continue
        final = RANK.get(a["status"]) == 2
        if (a["symbol"], a["side"]) != (b["symbol"], b["side"]) or \
           (a["entry"] is not None and a["entry"] != b["entry"]) or (final and a != b) or \
           RANK.get(b["status"], -1) < RANK.get(a["status"], -1):
            err("HISTORY_CHANGED", t, "сделка переписана или статус вернулся назад")
    for t, a in os_.items():
        if t not in ns:
            err("HISTORY_LOST", t, "срез исчез")
        elif ns[t] != a:
            err("HISTORY_CHANGED", t, "срез переписан")
    last = max((t for t in os_ if integer(t)), default=0)
    for table, before, after in (("сделка", ot, nt), ("срез", os_, ns)):
        for t in after.keys() - before.keys():
            if integer(t) and t <= last:
                err("BACKFILL", t, f"{table} добавлен(а) задним числом")


def audit(path, now=None, previous=None):
    data, copy_warn, errors, sha = load(path)
    warnings = list(copy_warn)
    err = lambda *x: errors.append(x)
    warn = lambda *x: warnings.append(x)
    trades = index(data["trades"], "trades", err)
    scans = index(data["scans"], "scans", err)

    last_observed = None
    for t in sorted(scans):
        s, seen = scans[t], scans[t]["observed"]
        if not integer(seen):
            err("OBSERVED", t, "observed не целое число")
            continue
        if seen < t:
            err("OBSERVED", t, "срез завершён раньше своей метки")
        if last_observed is not None and seen < last_observed:
            err("OBSERVED_ORDER", t, "observed меньше, чем у предыдущего среза")
        last_observed = max(seen, last_observed or seen)
        if now is not None and seen > now:
            err("FUTURE", t, "срез позже снятия копии")
        if not isinstance(s["decision"], str) or not s["decision"]:
            err("DECISION", t, "решение не записано")
        if s["decision"] == "plan":
            if seen >= t + M:
                err("LATE_PLAN", t, f"план опоздал: {seen - t} мс")
            if t not in trades:
                err("PLAN_WITHOUT_TRADE", t, "план в срезе есть, сделки нет")

    times = sorted(scans)
    holes = [(a, b) for a, b in zip(times, times[1:]) if b - a > M]
    clock = now if now is not None else last_observed
    counts, nets, linked = dict.fromkeys(RANK, 0), [], 0
    order = sorted(trades)
    for i, t in enumerate(order):
        r, scan = trades[t], scans.get(t)
        good = check_values(t, r, err, warn)
        status = r["status"]
        if status in counts:
            counts[status] += 1
        if scan is None or scan["decision"] != "plan":
            err("TRADE_WITHOUT_PLAN", t, "нет среза с decision='plan'")
            good = False
        else:
            linked += check_details(t, r, scan, err)
            good = good and integer(scan["observed"]) and t <= scan["observed"] < t + M
        if now is not None and t + {"entered": 2, "closed": 5}.get(status, 0) * M > now:
            err("TOO_EARLY", t, f"{status} раньше, чем возможно на момент копии")
            good = False
        if clock is not None and status in ("planned", "entered") and clock >= t + 100 * M:
            warn("STUCK", t, "попытка открыта дольше 100 минут")
        if i + 1 < len(order):
            gap = order[i + 1] - t
            if gap < 5 * M or status in ("planned", "entered"):
                err("OVERLAP", order[i + 1], f"новая попытка при занятой позиции от {t}")
            elif status == "gap" and gap < (97 if r["entry"] is None else 100) * M:
                warn("GAP_RELEASED_EARLY", t, "после gap новая попытка раньше, чем в PAPER-01")
        if good and status == "closed":
            nets.append(net_of(r["side"], r["entry"], r["exit"]))

    if previous is not None:
        old, _, old_schema, _ = load(previous)
        if old_schema:
            raise Unreadable("ранняя копия: схема отличается")
        compare(old, data, err)
    return {
        "ok": not errors,
        "sha256": sha,
        "counts": {"trades": len(data["trades"]), "scans": len(data["scans"]), **counts},
        # Пересчитанные значения. gap и нарушенные строки сюда не входят.
        "closed_valid": len(nets),
        "net_mean": math.fsum(nets) / len(nets) if nets else None,
        "scan_holes": {"count": len(holes), "minutes": sum((b - a) // M - 1 for a, b in holes)},
        "side_checked_against_details": linked,
        "errors": [dict(zip(("code", "t", "text"), e)) for e in errors],
        "warnings": [dict(zip(("code", "t", "text"), w)) for w in warnings],
        "not_provable": UNPROVABLE,
    }


def main():
    p = argparse.ArgumentParser(description="Приёмка копии журнала")
    p.add_argument("copy")
    p.add_argument("--now", type=int)
    p.add_argument("--previous")
    a = p.parse_args()
    try:
        report = audit(a.copy, a.now, a.previous)
    except (Unreadable, OSError) as e:
        print(json.dumps({"ok": False, "unreadable": str(e)}, ensure_ascii=False))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Независимая приёмка копии журнала enot-paper 1.0 (схема 524e8fc). Только stdlib.

python3 -I audit.py COPY.sqlite [--now MS] [--previous OLDER.sqlite]
Код выхода: 0 нарушений нет, 1 есть нарушения, 2 копия не читается.
Исходный файл не открывается через SQLite: проверяется временный дубль.
--now: время снятия копии, мс UTC. --previous: более ранняя копия.
При любом нарушении или сомнительном -wal итоги (closed_valid, net_mean) не выдаются.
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
TOL = 1e-9            # допуск на двоичную арифметику, процентные пункты
WINDOW = 95           # служба видит 95 последних минутных свечей
BOOK_AGE = 5_000      # предельный возраст котировки, мс
MAX_SPREAD = 0.05
WRITE_LIMIT = M       # запись одного среза дольше минуты невозможна: TimeoutStartSec=55
STEPS = (("entry", 2), ("exit", 5))
STATUSES = ("planned", "entered", "closed", "gap")
SCHEMA = {
    "trades": [("t", "INTEGER", 1), ("symbol", "TEXT", 0), ("side", "INTEGER", 0),
               ("status", "TEXT", 0), ("entry", "REAL", 0), ("exit", "REAL", 0),
               ("net", "REAL", 0), ("planned_at", "INTEGER", 0), ("entry_at", "INTEGER", 0),
               ("exit_at", "INTEGER", 0), ("finished_at", "INTEGER", 0)],
    "scans": [("t", "INTEGER", 1), ("observed", "INTEGER", 0),
              ("decision", "TEXT", 0), ("details", "TEXT", 0)],
    "fills": [("t", "INTEGER", 1), ("kind", "TEXT", 2), ("boundary", "INTEGER", 0),
              ("observed", "INTEGER", 0), ("price", "REAL", 0), ("book", "TEXT", 0)],
}
SYMBOL = re.compile(r"\w{1,32}USDT")
UNPROVABLE = [
    "метки времени поставила сама служба: согласованно подделанный журнал пройдёт проверку",
    "цены равны закрытиям М1 на t+2 и t+5: самих свечей в журнале нет",
    "сделка была исполнима: net считается по закрытиям М1, а не по bid/ask",
    "motion посчитан верно: в срезе только его результат, без ряда цен",
    "самые ранние и самые поздние строки не удалены, если нет более ранней копии",
]


class Unreadable(Exception):
    pass


def integer(x):
    return isinstance(x, int) and not isinstance(x, bool)


def number(x):
    return (integer(x) or isinstance(x, float)) and math.isfinite(x)


def price(x):
    return isinstance(x, float) and math.isfinite(x) and x > 0


def symbol(x):
    return isinstance(x, str) and SYMBOL.fullmatch(x) is not None and x != "BTCUSDT"


def net_of(side, entry, exit_):
    r = exit_ / entry
    return 100 * (side * (r - 1) - COST * (1 + r))


def parse(text):
    def refuse(x):
        raise ValueError(x)
    try:
        return json.loads(text, parse_constant=refuse)
    except (TypeError, ValueError, RecursionError):
        return ...


def book_fault(book, seen):
    """Почему котировка [время, bid, ask, спред %] негодна. None, если годна."""
    if not isinstance(book, list) or len(book) != 4 or not integer(book[0]) or \
       not all(number(x) for x in book[1:]):
        return "нужны время, bid, ask и спред"
    at, bid, ask, spread = book
    if not 0 < bid <= ask:
        return "bid и ask не образуют рынок"
    if abs(spread - 200 * (ask - bid) / (ask + bid)) > TOL:
        return "спред не равен расчёту по bid и ask"
    if not 0 <= seen - at <= BOOK_AGE:
        return f"возраст котировки {seen - at} мс"
    return None


# --- чтение копии

def parts(path):
    return [p for p in (path, Path(f"{path}-wal"), Path(f"{path}-journal")) if p.exists()]


def digest(path):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in parts(path)}


def load(path):
    """Вернуть (таблицы, сомнения в целости, ошибки схемы, sha256)."""
    path = Path(path)
    if not path.is_file():
        raise Unreadable(f"нет файла {path.name}")
    before, doubt = digest(path), []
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
            doubt.append(("WAL_ABSENT", None, "режим WAL, файла -wal нет: проверить способ копирования"))
        if wal.exists() and wal.stat().st_size:
            raw = wal.read_bytes()
            page = int.from_bytes(raw[8:12], "big")
            if len(raw) < 32 or (len(raw) - 32) % (page + 24):
                doubt.append(("WAL_TORN", None, "-wal обрезан, последние записи могли пропасть"))
        db = None
        try:
            db = sqlite3.connect(copy)
            data, schema, bad = {}, [], []
            for (text,) in db.execute("PRAGMA integrity_check"):
                if str(text).startswith(("CHECK constraint failed", "NULL value in")):
                    schema.append(("CONSTRAINT", None, str(text)))
                elif text != "ok":
                    bad.append(str(text))
            if bad:
                raise Unreadable("integrity_check: " + "; ".join(bad[:3]))
            for table, want in SCHEMA.items():
                got = [(r[1], r[2].upper(), r[5]) for r in db.execute(f"PRAGMA table_info({table})")]
                if not {c[0] for c in want} <= {c[0] for c in got}:
                    raise Unreadable(f"таблица {table}: нет нужных колонок, это не схема enot-paper 1.0")
                if not set(want) <= set(got) or sum(c[2] > 0 for c in got) != sum(c[2] > 0 for c in want):
                    schema.append(("SCHEMA", None, f"{table}: типы или первичный ключ отличаются"))
                names = [c[0] for c in want]
                rows = db.execute(f"SELECT {','.join(names)} FROM {table}")
                data[table] = [dict(zip(names, r)) for r in rows]
        except (sqlite3.Error, UnicodeDecodeError) as e:
            raise Unreadable(f"SQLite: {e}") from None
        finally:
            if db is not None:
                db.close()
    return data, doubt, schema, before


def index(rows, table, err):
    """Строки по t, для fills по (t, kind). Дубли и негодные метки остаются только ошибкой."""
    out = {}
    for r in rows:
        t = r["t"]
        key = (t, r["kind"]) if table == "fills" else t
        if not integer(t) or t <= 0 or t % M:
            err("TIME", t, f"{table}: t не на границе минуты")
        elif table == "fills" and r["kind"] not in ("entry", "exit"):
            err("FILL_KIND", t, "fills: вид записи не entry и не exit")
        elif key in out:
            err("DUPLICATE", t, f"{table}: повтор ключа")
        else:
            out[key] = r
    return out


# --- один срез

def read_details(scan, err):
    """Проверить details и заново отобрать кандидатов. Вернуть (details, candidates, лидеры)."""
    t, seen, d = scan["t"], scan["observed"], parse(scan["details"])
    if not isinstance(d, dict) or not isinstance(d.get("candidates"), dict) or \
       not isinstance(d.get("rank"), list) or not integer(d.get("missing_minutes")):
        err("DETAILS", t, "нет обязательных полей candidates, rank, missing_minutes")
        return {}, {}, []
    leaders = []
    for name, c in d["candidates"].items():
        if not symbol(name):
            err("CANDIDATE", t, "недопустимый символ кандидата")
        elif c in ("missing", "quiet"):
            continue
        elif not isinstance(c, dict) or not all(number(c.get(k)) for k in ("side", "score", "drift", "band")) \
                or c["band"] <= 0 or not isinstance(c.get("path5"), list) or "book" not in c:
            err("CANDIDATE", t, f"{name}: запись кандидата неполная")
        else:
            ratio = c["drift"] / c["band"]
            if c["side"] != (1 if ratio >= .6 else -1 if ratio <= -.6 else 0):
                err("DIRECTION", t, f"{name}: сторона не следует из drift и band")
            fault = c["book"] is not None and book_fault(c["book"], seen)
            if fault:
                err("BOOK", t, f"{name}: {fault}")
            elif c["side"] and c["book"] and c["book"][3] <= MAX_SPREAD:
                leaders.append((-c["score"], name, c["side"]))
    leaders.sort()
    if d["rank"] != [x[1] for x in leaders]:
        err("RANK", t, "rank не совпадает с отбором по записанным кандидатам")
    return d, d["candidates"], leaders


def check_plan(t, d, cands, leaders, trade, err):
    """План в срезе, лучший кандидат и строка сделки должны говорить об одном."""
    chosen = cands.get(d.get("symbol")) if isinstance(d.get("symbol"), str) else None
    if not leaders or not isinstance(chosen, dict):
        err("PLAN_DETAILS", t, "план не опирается на записанного кандидата")
    else:
        score, name, side = leaders[0]
        want = {"symbol": name, "side": side, "score": -score, "drift": cands[name]["drift"],
                "band": cands[name]["band"], "ties": [x[1] for x in leaders if x[0] == score],
                "delta5": cands[name]["path5"][-1] if cands[name]["path5"] else None}
        wrong = [k for k, v in want.items() if k not in d or d[k] != v]
        if wrong:
            err("PLAN_DETAILS", t, "план не равен лучшему кандидату: " + ", ".join(wrong))
    if trade is None:
        err("PLAN_WITHOUT_TRADE", t, "план в срезе есть, сделки нет")
    elif (d.get("symbol"), d.get("side")) != (trade["symbol"], trade["side"]):
        err("PLAN_MISMATCH", t, "символ или сторона отличаются от записи среза")


def decide(scan, busy, cands, leaders):
    if busy:
        return "hold"
    if scan["observed"] >= scan["t"] + M:
        return "stale"
    if not cands or sum(c != "missing" for c in cands.values()) < len(cands) * .8:
        return "partial"
    return "plan" if leaders else "skip"


# --- повтор журнала

def replay(scans, trades, fills, err):
    """Пройти срезы по порядку и сверить, что служба обязана была записать.

    Вернуть {t: {entry|exit: исполнение}} для сделок, прошедших через журнал.
    """
    order = sorted(t for t in scans if integer(scans[t]["observed"]))
    done, used, busy, before = {}, set(), None, None

    def stamp(name, value, scan, after):
        """Метка принадлежит транзакции этого среза."""
        seen = scan["observed"]
        if not integer(value):
            err("STAMP", busy["t"], f"{name}: нет метки")
        elif not seen <= value < min(after, seen + WRITE_LIMIT):
            err("STAMP", busy["t"], f"{name}: вне записи среза {scan['t']}, {value - seen} мс от observed")

    def finish(status):
        nonlocal busy
        row = busy["row"]
        if row is not None:
            if row["status"] != status:
                err("STATUS", busy["t"], f"статус {row['status']!r}, по журналу {status}")
            filled = done[busy["t"]]
            empty = [k for k in ("entry", "exit") if k not in filled]
            extra = [n for k in empty for n in (k, k + "_at") if row[n] is not None]
            extra += ["net"] * (status != "closed" and row["net"] is not None)
            extra += ["finished_at"] * (status in ("planned", "entered") and row["finished_at"] is not None)
            if extra:
                err("UNEXPECTED_VALUE", busy["t"], f"{status}: лишние значения " + ", ".join(extra))
        busy = None

    def settle(scan, cands, after):
        t, start, row = scan["t"], busy["t"], busy["row"]
        for kind, minutes in STEPS:
            at = start + minutes * M
            if kind in done[start]:
                continue
            if t < at:
                return
            if t - at >= WINDOW * M:
                if row is not None:
                    stamp("finished_at", row["finished_at"], scan, after)
                finish("gap")
                return
            if cands.get(busy["symbol"], "missing") == "missing":
                return
            fact = done[start][kind] = {"boundary": at, "observed": scan["observed"], "scan": t, "book": False}
            f = fills.get((start, kind))
            used.add((start, kind))
            if f is None:
                err("FILL_MISSING", start, f"{kind}: срез {t} обязан был записать исполнение")
            else:
                if f["boundary"] != at:
                    err("FILL_BOUNDARY", start, f"{kind}: граница свечи не t+{minutes} мин")
                if f["observed"] != scan["observed"]:
                    err("FILL_OBSERVED", start, f"{kind}: observed не равен срезу {t}")
                if not price(f["price"]) or (row is not None and row[kind] != f["price"]):
                    err("FILL_PRICE", start, f"{kind}: цена негодна или не равна цене в trades")
                book = parse(f["book"])
                if book is not None:
                    fault = "не JSON" if book is ... else book_fault(book, scan["observed"])
                    if t != at or scan["observed"] >= at + M:
                        err("BOOK_AFTER_PAUSE", start, f"{kind}: котировка записана при догрузке")
                    elif fault:
                        err("BOOK", start, f"{kind}: {fault}")
                    else:
                        fact["book"] = True
            if row is not None:
                stamp(kind + "_at", row[kind + "_at"], scan, after)
                if kind == "exit":
                    stamp("finished_at", row["finished_at"], scan, after)
                    if integer(row["entry_at"]) and integer(row["exit_at"]) and row["entry_at"] > row["exit_at"]:
                        err("STAMP", start, "entry_at позже exit_at")
                    if row["exit_at"] != row["finished_at"]:
                        err("STAMP", start, "exit_at и finished_at служба пишет одним значением")
        finish("closed")

    for i, t in enumerate(order):
        scan = scans[t]
        after = scans[order[i + 1]]["observed"] if i + 1 < len(order) else math.inf
        d, cands, leaders = read_details(scan, err)
        gap = (t - before) // M - 1 if before else 0
        # У первого среза копии предыдущего нет: ненулевой пропуск значит, что начало удалено.
        if d and d["missing_minutes"] != gap:
            err("SCANS_LOST", t, f"missing_minutes {d['missing_minutes']}, по соседним срезам {gap}")
        before = t
        if busy:
            settle(scan, cands, after)
        want, got = decide(scan, busy is not None, cands, leaders), scan["decision"]
        # План, не успевший записаться до t+60 с, служба честно помечает stale.
        if got != want and not (want == "plan" and got == "stale" and "symbol" in d):
            err("DECISION", t, f"решение {got!r}, по записанному срезу {want}")
        if got == "plan":
            if scan["observed"] >= t + M:
                err("LATE_PLAN", t, f"план опоздал: {scan['observed'] - t} мс")
            row = trades.get(t)
            check_plan(t, d, cands, leaders, row, err)
            if busy:
                err("OVERLAP", t, f"новая попытка при занятой позиции от {busy['t']}")
                finish("entered" if done[busy["t"]] else "planned")
            busy = {"t": t, "row": row, "symbol": row["symbol"] if row else d.get("symbol")}
            if not isinstance(busy["symbol"], str):
                busy["symbol"] = ""
            done[t] = {}
            if row is not None:
                stamp("planned_at", row["planned_at"], scan, min(after, t + M))
    if busy:
        finish("entered" if done[busy["t"]] else "planned")
    for t in trades.keys() - done.keys():
        err("TRADE_WITHOUT_PLAN", t, "нет среза с decision='plan'")
    for t, kind in sorted(fills.keys() - used):
        err("FILL_ORPHAN", t, f"{kind}: исполнение не следует из журнала")
    return done


def check_values(t, r, err):
    if not symbol(r["symbol"]):
        err("SYMBOL", t, "недопустимый символ")
    if not integer(r["side"]) or r["side"] not in (1, -1):
        err("SIDE", t, "сторона не 1 и не -1")
        return
    if r["status"] not in STATUSES:
        err("STATUS", t, "неизвестный статус")
    if r["status"] != "closed":
        return
    if not price(r["entry"]) or not price(r["exit"]) or not number(r["net"]):
        err("VALUE", t, "closed: entry, exit или net отсутствует либо негоден")
        return
    want = net_of(r["side"], r["entry"], r["exit"])
    if not abs(r["net"] - want) <= TOL:
        other = abs(r["net"] - net_of(-r["side"], r["entry"], r["exit"])) <= TOL
        err("NET_OPPOSITE_SIDE" if other else "NET", t, f"net {r['net']:.8f}, по формуле {want:.8f}")


def check_clock(scans, trades, fills, now, err):
    last = None
    for t in sorted(scans):
        seen = scans[t]["observed"]
        if not integer(seen):
            err("OBSERVED", t, "observed не целое число")
            continue
        if seen < t:
            err("OBSERVED", t, "срез завершён раньше своей метки")
        if last is not None and seen <= last:
            err("OBSERVED_ORDER", t, "observed не больше, чем у предыдущего среза")
        last = max(seen, last or seen)
    if now is None:
        return
    for rows, names in ((scans, ("observed",)), (fills, ("observed",)),
                        (trades, ("planned_at", "entry_at", "exit_at", "finished_at"))):
        for r in rows.values():
            for n in names:
                if integer(r[n]) and r[n] > now:
                    err("FUTURE", r["t"], f"{n} позже снятия копии")


def compare(old, new, err):
    """Ранняя копия против поздней: журнал только дополняется."""
    def key(table, r):
        return (r["t"], r["kind"]) if table == "fills" else r["t"]
    last = max((r["observed"] for r in old["scans"] if integer(r["observed"])), default=0)
    for table in SCHEMA:
        a, b = ({key(table, r): r for r in d[table]} for d in (old, new))
        for k, r in a.items():
            if k not in b:
                err("HISTORY_LOST", r["t"], f"{table}: строка исчезла")
                continue
            # Открытая сделка вправе получить новые значения, но не сменить записанные.
            live = table == "trades" and r["status"] in ("planned", "entered")
            if any(v != b[k][n] for n, v in r.items()
                   if not (live and (v is None or n == "status"))) or \
               (r.get("status") == "entered" and b[k]["status"] == "planned"):
                err("HISTORY_CHANGED", r["t"], f"{table}: строка переписана")
        stamp = "planned_at" if table == "trades" else "observed"
        for k in b.keys() - a.keys():
            if integer(b[k][stamp]) and b[k][stamp] <= last:
                err("BACKFILL", b[k]["t"], f"{table}: строка добавлена задним числом")


# --- итоги

def mean(values):
    return math.fsum(values) / len(values) if values else None


def timing(done):
    """Задержка съёма после границы свечи и догрузка после паузы считаются раздельно."""
    on, late = [], []
    for f in (f for x in done.values() for f in x.values()):
        (on if on_time(f) else late).append(f)
    return {
        "on_boundary": {"fills": len(on), "with_book": sum(f["book"] for f in on),
                        "max_ms_after_boundary": max((f["observed"] - f["boundary"] for f in on), default=None)},
        "after_pause": {"fills": len(late), "with_book": sum(f["book"] for f in late),
                        "max_pause_minutes": max(((f["scan"] - f["boundary"]) // M for f in late), default=None),
                        # Задержка внутри самого среза, без длины паузы.
                        "max_ms_after_scan": max((f["observed"] - f["scan"] for f in late), default=None)},
    }


def on_time(f):
    return f["scan"] == f["boundary"] and f["observed"] < f["boundary"] + M


def summary(trades, done):
    groups = {"on_time_both_books": [], "on_time_book_missing": [], "after_pause": []}
    hindsight, everything = 0, []
    for t, r in trades.items():
        if r["status"] != "closed":
            continue
        entry, exit_ = done[t]["entry"], done[t]["exit"]
        value = net_of(r["side"], r["entry"], r["exit"])
        everything.append(value)
        name = "after_pause" if not (on_time(entry) and on_time(exit_)) else \
            "on_time_both_books" if entry["book"] and exit_["book"] else "on_time_book_missing"
        groups[name].append(value)
        hindsight += entry["observed"] >= exit_["boundary"]
    return {"closed_valid": len(everything), "net_mean": mean(everything),
            "groups": {k: {"closed": len(v), "net_mean": mean(v)} for k, v in groups.items()},
            # Вход записан, когда свеча выхода уже закрылась.
            "entry_seen_after_exit_boundary": hindsight}


def audit(path, now=None, previous=None):
    data, doubt, errors, sha = load(path)
    err = lambda *x: errors.append(x)
    trades, scans, fills = (index(data[k], k, err) for k in ("trades", "scans", "fills"))
    check_clock(scans, trades, fills, now, err)
    for t in sorted(trades):
        check_values(t, trades[t], err)
    done = replay(scans, trades, fills, err)
    if previous is not None:
        old, old_doubt, old_schema, _ = load(previous)
        if old_schema:
            raise Unreadable("ранняя копия: схема отличается")
        # A missing tail in the baseline can hide a lost trade in the new copy.
        doubt.extend(("PREVIOUS_" + code, t, "предыдущая копия: " + reason)
                     for code, t, reason in old_doubt)
        compare(old, data, err)
    times = sorted(scans)
    holes = [(b - a) // M - 1 for a, b in zip(times, times[1:]) if b - a > M]
    withheld = sorted({e[0] for e in errors + doubt})
    counts = {s: sum(r["status"] == s for r in data["trades"]) for s in STATUSES}
    empty = {"closed_valid": None, "net_mean": None, "groups": None, "entry_seen_after_exit_boundary": None}
    as_dicts = lambda rows: [dict(zip(("code", "t", "text"), x)) for x in rows]
    return {
        "ok": not errors,
        "sha256": sha,
        "counts": {**{k: len(v) for k, v in data.items()}, **counts},
        # Итоги только по целому журналу. Причины отказа в withheld.
        **(empty if withheld else summary(trades, done)),
        "withheld": withheld,
        "timing": None if withheld else timing(done),
        "scan_holes": {"count": len(holes), "minutes": sum(holes)},
        "ms_since_last_scan": now - times[-1] if now is not None and times else None,
        "errors": as_dicts(errors),
        "warnings": as_dicts(doubt),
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
    except Exception as e:  # любой сбой проверки равен отказу, а не успеху
        text = str(e) if isinstance(e, (Unreadable, OSError)) else f"сбой проверки {type(e).__name__}: {e}"
        print(json.dumps({"ok": False, "unreadable": text}, ensure_ascii=False))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

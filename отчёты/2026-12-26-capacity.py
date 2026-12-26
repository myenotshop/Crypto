"""BT-LEVEL-02. Проверка конкуренции входов по известным меткам M5.
python3 2026-12-26-capacity.py audit.zip — Python 3.10+, только стандартная библиотека.
Никакого исполнения ордеров. Это диагностика архива, без модели капитала.
"""
from collections import Counter
from csv import DictReader
from datetime import datetime
from hashlib import sha256
from io import StringIO
from itertools import groupby
from math import isclose
from statistics import mean
from sys import argv
from zipfile import ZipFile

DIGEST = "e97e7ce5012a0814b0458c7ea0fa545ae9f3d00087795df1755cf2ce660c2635"


def read(path):
    with ZipFile(path) as z:
        raw = z.read("outcomes.csv")
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Нужен исходный outcomes.csv версии 474663d7")
    rows = list(DictReader(StringIO(raw.decode("utf-8")), delimiter=";"))
    assert len(rows) == 10544
    for r in rows:
        r["net"] = float(r["pct"])
        if r["traded"] == "0":
            assert r["net"] == 0
            continue
        assert r["traded"] == "1" and r["side"] in ("long", "short")
        for k in ("entry_t", "exit_t"):
            r[k] = datetime.fromisoformat(r[k].replace("Z", "+00:00"))
        assert r["entry_t"] <= r["exit_t"]
        q = float(r["exit_price"]) / float(r["entry_price"])
        r["gross"] = (100 if r["side"] == "long" else -100) * (q - 1)
        r["mult"] = 1 + q
        assert isclose(r["gross"] - .07 * r["mult"], r["net"], abs_tol=1e-8)
    return [r for r in rows if r["role"] == "signal"]


def select(rows, reverse=False, reuse=False):
    # До выбора видим лишь время входа, тикер, сторону и уже занятый интервал.
    # Выход выбранной строки только освобождает место при наступлении его времени.
    free = None
    for stamp, batch in groupby(sorted(rows, key=lambda r: r["entry_t"]), key=lambda r: r["entry_t"]):
        if free is not None and (stamp < free or (not reuse and stamp == free)):
            continue
        group = list(batch)
        key = lambda r: (r["symbol"], r["side"], r["id"])
        chosen = sorted(group, key=key, reverse=reverse)[0]
        yield chosen
        free = chosen["exit_t"]


def describe(rows, total):
    gross = mean(r["gross"] for r in rows)
    mult = mean(r["mult"] for r in rows)
    net = mean(r["net"] for r in rows)
    # Базисные пункты на сторону, при одинаковом проценте входа и выхода.
    print(len(rows), *(f"{x:+.6f}" for x in (gross, net, net * len(rows) / total, 100 * gross / mult)))


def check():
    def row(t, end, sym):
        return dict(entry_t=t, exit_t=end, symbol=sym, side="long", id=sym+str(t))
    r = [row(0,2,"B"), row(0,2,"A"), row(1,1,"C"), row(2,3,"D"), row(3,3,"E")]
    assert list(select(r)) == [r[1], r[4]]
    assert list(select(r, True)) == [r[0], r[4]]
    assert list(select(r, reuse=True)) == [r[1], r[3], r[4]]
    assert list(select(r[::-1])) == list(select(r))
    assert list(select([])) == []


def main(path):
    if not __debug__:
        raise ValueError("Работать без ключа -O")
    check()
    data = read(path)
    ids = None
    print("N   gross/вход%  net/вход%  net/сигнал%  граница расходов, б.п./сторона")
    for code in ("A", "B"):
        for goal in ("3pct", "2R"):
            signals = [r for r in data if r["entry"] == code and r["exit"] == goal]
            keys = {r["id"] for r in signals}
            assert len(signals) == len(keys) == 1318
            if ids is None:
                ids = keys
            assert ids == keys
            rows = [r for r in signals if r["traded"] == "1"]
            counts = Counter(r["entry_t"] for r in rows)
            busy = sum(any(r["entry_t"] < t < r["exit_t"] for r in rows) * n for t,n in counts.items())
            print(code, goal, "занято ранее", busy, "в группах с одной меткой",
                  sum(n for n in counts.values() if n > 1))
            describe(rows, len(signals))
            for reuse in (False, True):
                for reverse in (False, True):
                    s = list(select(rows, reverse, reuse))
                    assert len({x["entry_t"] for x in s}) == len(s)
                    assert all((a["exit_t"] <= b["entry_t"] if reuse else a["exit_t"] < b["entry_t"])
                               for a,b in zip(s,s[1:]))
                    assert list(select(rows[::-1], reverse, reuse)) == s
                    print("разрешить совпадение", reuse, "обратный порядок", reverse, end=" ")
                    describe(s, len(signals))


if __name__ == "__main__":
    main(argv[1])

"""Постоянные коды рядов и проверка состава архива. Прототип HQ-INFRA-01B, только стандартная библиотека.

Код k выдаётся один раз и навсегда. Список активных рядов хранится версиями с моментом начала (UTC, мс).
Время сделки — t (биржа), время OI — received (сборщик), как в tools/enot-flow/store.mjs.
"""
import copy, hashlib, json, sys

LEGACY = [(m, s) for m in ("spot", "um") for s in
          ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "LINKUSDT")]
# Допустимая тишина на краях периода и внутри OI. Взято из действующего check.py.
SILENCE = {"trades": 180_000, "oi": 100_000}
TIME = {"trades": "t", "oi": "received"}


class Bad(ValueError):
    pass


def need(ok, why):
    if not ok:
        raise Bad(why)


def _sha(reg, v):
    body = {x: v[x] for x in ("v", "from", "trades", "oi", "note", "prev")}
    body["new"] = [s for s in reg["series"] if s["since"] == v["v"]]
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def validate(reg):
    series, versions = reg["series"], reg["versions"]
    need([(s["market"], s["symbol"]) for s in series[:12]] == LEGACY
         and all(s["gen"] == 1 and s["since"] == 1 for s in series[:12]), "коды 0–11 изменены")
    need([s["k"] for s in series] == list(range(len(series))), "коды не подряд")
    need(all(s["market"] in ("spot", "um") for s in series), "неизвестный рынок")
    names = [(s["market"], s["symbol"], s["gen"]) for s in series]
    need(len(set(names)) == len(names), "один ряд под двумя кодами")
    need(versions and versions[0]["from"] == 0, "нет исходной версии")
    prev = ""
    for i, v in enumerate(versions):
        need(v["v"] == i + 1 and v["prev"] == prev, "нарушен порядок версий")
        need(type(v["from"]) is int and (i == 0 or v["from"] > versions[i-1]["from"]),
             "время версии не растёт")
        for kind in ("trades", "oi"):
            need(v[kind] == sorted(set(v[kind])), "состав с повтором или не по порядку")
        known = {s["k"] for s in series if s["since"] <= v["v"]}
        need(set(v["trades"]) <= known, "в составе неизвестный код")
        need(v["oi"] == [k for k in v["trades"] if series[k]["market"] == "um"],
             "состав OI не совпал с фьючерсами")
        live = [names[k][:2] for k in v["trades"]]
        need(len(set(live)) == len(live), "две жизни одного рынка активны вместе")
        need(v["sha"] == _sha(reg, v), "содержимое версии изменено")
        prev = v["sha"]
    need(all(1 <= s["since"] <= len(versions) for s in series), "ряд без версии")
    return reg


def extends(old, new):
    """Новый справочник обязан начинаться со старого без единой правки."""
    validate(old), validate(new)
    need(new["series"][:len(old["series"])] == old["series"], "прежний код переопределён или удалён")
    need(new["versions"][:len(old["versions"])] == old["versions"], "история составов переписана")
    return new


def initial():
    reg = {"series": [dict(k=k, market=m, symbol=s, gen=1, since=1) for k, (m, s) in enumerate(LEGACY)],
           "versions": [{"v": 1, "from": 0, "trades": list(range(12)), "oi": list(range(6, 12)),
                         "note": "исходный состав enot-flow", "prev": ""}]}
    reg["versions"][0]["sha"] = _sha(reg, reg["versions"][0])
    return validate(reg)


def change(reg, at, want, note, fresh=()):
    """want — полный желаемый набор (рынок, символ), порядок не важен.

    Возврат пары даёт прежний код. fresh перечисляет ряды, где под старым именем биржа
    открыла другой контракт или начала номера сделок заново: им выдаётся новый код.
    """
    validate(reg)
    new, want, fresh = copy.deepcopy(reg), set(want), set(fresh)
    need(fresh <= want, "новая жизнь вне состава")
    v, trades = len(new["versions"]) + 1, []
    for m, s in sorted(want):
        old = [x for x in new["series"] if (x["market"], x["symbol"]) == (m, s)]
        if not old or (m, s) in fresh:
            old.append(dict(k=len(new["series"]), market=m, symbol=s, gen=len(old) + 1, since=v))
            new["series"].append(old[-1])
        trades.append(old[-1]["k"])
    trades.sort()
    need(trades != new["versions"][-1]["trades"], "состав не изменился")
    ver = {"v": v, "from": at, "trades": trades,
           "oi": [k for k in trades if new["series"][k]["market"] == "um"],
           "note": note, "prev": new["versions"][-1]["sha"]}
    new["versions"].append(ver)
    ver["sha"] = _sha(new, ver)
    return extends(reg, new)


def periods(reg, lo, hi):
    """Отрезки [lo, hi), внутри каждого состав постоянен."""
    vs = reg["versions"]
    for i, v in enumerate(vs):
        a, b = max(lo, v["from"]), min(hi, vs[i+1]["from"] if i + 1 < len(vs) else hi)
        if a < b:
            yield v, a, b


def _paused(con, reg, k, gap, lo, hi):
    """Разрыв номеров целиком объясняется отключением ряда по справочнику."""
    q = "SELECT t FROM trades WHERE k=? AND id=?"
    before, after = con.execute(q, (k, gap[0]-1)).fetchone(), con.execute(q, (k, gap[1]+1)).fetchone()
    if not before or not after:
        return False
    off = [(a, b) for v, a, b in periods(reg, before[0], after[0] + 1) if k not in v["trades"]]
    lim = SILENCE["trades"]
    return bool(off) and off[0][0] - before[0] <= lim and after[0] - off[-1][1] <= lim \
        and all(x[1] == y[0] for x, y in zip(off, off[1:]))


def check(con, reg, lo, hi):
    """problems — архив не соответствует справочнику. holes — известные потери данных.

    Архив принимается без оговорок только при двух пустых списках.
    """
    validate(reg)
    need(lo < hi, "пустой период")
    problems, holes, rows = [], [], []
    for kind in ("trades", "oi"):
        col, lim = TIME[kind], SILENCE[kind]
        real = " AND error IS NULL" if kind == "oi" else ""
        previous = {}
        for v, a, b in periods(reg, lo, hi):
            seen = {k: (x, y) for k, x, y in con.execute(
                f"SELECT k,min({col}),max({col}) FROM {kind} WHERE {col}>=? AND {col}<?{real} GROUP BY k", (a, b))}
            any_rows = {k for k, in con.execute(
                f"SELECT DISTINCT k FROM {kind} WHERE {col}>=? AND {col}<?", (a, b))}
            for k in sorted(any_rows - set(v[kind])):
                problems.append([kind, k, v["v"], "лишний ряд"])
            for k in v[kind]:
                if k not in seen:
                    problems.append([kind, k, v["v"], "ряд отсутствует"])
                    continue
                if seen[k][0] - a > lim:
                    problems.append([kind, k, v["v"], "начался поздно"])
                if b - seen[k][1] > lim:
                    problems.append([kind, k, v["v"], "оборвался раньше"])
                if kind == "oi":
                    if k in previous and seen[k][0] - previous[k] > lim:
                        holes.append(["oi", k, previous[k], seen[k][0]])
                    for x, y in con.execute(
                            "SELECT p,received FROM (SELECT received,lag(received) OVER (ORDER BY received) p "
                            "FROM oi WHERE k=? AND received>=? AND received<? AND error IS NULL) "
                            "WHERE received-p>?", (k, a, b, lim)):
                        holes.append(["oi", k, x, y])
            # Не связываем раздельные интервалы, если ряд был отключён.
            previous = {k: seen[k][1] for k in v[kind] if k in seen}
    for k, n, x, y in con.execute("SELECT k,count(*),min(id),max(id) FROM trades WHERE t>=? AND t<? "
                                  "GROUP BY k ORDER BY k", (lo, hi)).fetchall():
        rows.append([k, n, x, y])
        gaps = con.execute("SELECT lo,hi FROM gaps WHERE k=? AND hi>=? AND lo<=? ORDER BY lo", (k, x, y)).fetchall()
        # По каждому коду отдельно: общая сумма могла бы скрыть взаимную компенсацию.
        if y - x + 1 - n != sum(min(h, y) - max(g, x) + 1 for g, h in gaps):
            problems.append(["trades", k, None, "разрыв номеров не записан"])
        holes += [["trades", k, *g] for g in gaps if k >= len(reg["series"]) or not _paused(con, reg, k, g, lo, hi)]
    oi = [list(r) for r in con.execute("SELECT k,count(*),min(received),max(received) FROM oi WHERE received>=? "
                                       "AND received<? AND error IS NULL GROUP BY k ORDER BY k", (lo, hi))]
    return {"problems": problems, "holes": holes, "trades": rows, "oi": oi}


def manifest(con, reg, lo, hi):
    """Кладётся рядом с архивом, чтобы коды читались без текущего справочника."""
    return {"lo": lo, "hi": hi, "registry": copy.deepcopy(reg), "result": check(con, reg, lo, hi)}


def verify(con, man, current):
    """Архив читается по своему справочнику. Текущий обязан его продолжать."""
    extends(man["registry"], current)
    need(all(v["from"] >= man["hi"] for v in current["versions"][len(man["registry"]["versions"]):]),
         "состав изменён задним числом внутри архива")
    now = check(con, man["registry"], man["lo"], man["hi"])
    need(json.loads(json.dumps(now)) == json.loads(json.dumps(man["result"])), "содержимое архива изменилось")
    return now


def load(path):
    with open(path, encoding="utf8") as f:
        return validate(json.load(f))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "init":
        with open(sys.argv[2], "x", encoding="utf8") as f:
            json.dump(initial(), f, ensure_ascii=False, indent=1)
    elif len(sys.argv) == 2:
        print("ok", load(sys.argv[1])["versions"][-1]["sha"])
    else:
        raise SystemExit("registry.py FILE | registry.py init NEW_FILE")

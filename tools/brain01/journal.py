"""Local research journal. No network, broker, credentials or trading commands."""
import json
import sqlite3
import sys
import time
from pathlib import Path

COMMON = "id session mode idea attempt symbol kind at_ms"
FIELDS = {
    "scan": "universe_ref coverage candidates source",
    "decision": "scan actor rules setup inputs action why invalidation horizon_ms plan",
    "execution": "decision evidence_ref event qty remaining price fee",
    "review": "decision through_ms status result_ref",
}
ACTIONS = {"wait", "pass", "unknown", "plan", "hold", "reduce", "exit"}
def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def exact(v, keys):
    require(isinstance(v, dict) and set(v) == set(keys.split()), "Проверь поля " + keys)

def word(v):
    return isinstance(v, str) and bool(v.strip())

def num(v):
    return type(v) in (int, float) and abs(v) < float("inf")

def stamp(v):
    return type(v) is int and 0 < v < 2**63

def connect(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS log(seq INTEGER PRIMARY KEY,id TEXT UNIQUE,recorded_ms INTEGER,body TEXT)")
    return db

def append(db, row):
    """Insert one event. An exact retry is idempotent. Never overwrite a decision."""
    kind = row.get("kind")
    require(kind in FIELDS, "Неизвестное событие")
    exact(row, COMMON+" "+FIELDS[kind])
    for k in ("session", "id", "idea", "symbol"):
        require(word(row[k]), k)
    mode, t, n = row["mode"], row["at_ms"], row["attempt"]
    require(mode in ("shadow", "sim1", "replay", "fixture"), "Только тренировочные режимы")
    require(stamp(t) and type(n) is int and n >= 0, "Время или номер попытки")
    body = json.dumps(row, ensure_ascii=False, allow_nan=False, sort_keys=True)
    with db:
        db.execute("BEGIN IMMEDIATE")
        prev = db.execute("SELECT body FROM log WHERE id=?", (row["id"],)).fetchone()
        if prev:
            require(prev[0] == body, "Изменение ранее записанного события")
            return False
        def parent(field, expected):
            hit = db.execute("SELECT body FROM log WHERE id=?", (row[field],)).fetchone()
            require(hit, "Сначала запиши " + expected)
            old = json.loads(hit[0])
            keys = ("session", "mode") if expected == "scan" else ("session","mode","symbol","idea","attempt")
            require(old["kind"] == expected and all(old[k]==row[k] for k in keys)
                    and old["at_ms"] <= t, "Несовместимая ссылка или время")
            return old
        if kind == "scan":
            require(n == 0 and word(row["source"]) and word(row["universe_ref"]), "Срез и источник")
            require(row["coverage"] in ("full","partial","gap","manual"), "Покрытие")
            require(isinstance(row["candidates"],list) and all(map(word,row["candidates"])), "Кандидаты")
        elif kind == "decision":
            scan = parent("scan", "scan")
            require(row["symbol"] in scan["candidates"], "Нет инструмента в срезе")
            require(all(word(row[k]) for k in ("actor","rules","setup","why","invalidation")), "Основание")
            require(row["action"] in ACTIONS and stamp(row["horizon_ms"]), "Действие или горизонт")
            require(isinstance(row["inputs"],dict) and row["inputs"], "Нет наблюдений")
            usable = False
            for name, x in row["inputs"].items():
                exact(x, "source event_ms available_ms status value")
                require(word(name) and word(x["source"]), "Источник")
                if x["status"] == "missing":
                    require(x["value"] is x["available_ms"] is x["event_ms"] is None, "Пропуск не равен нулю")
                else:
                    require(x["status"] in ("ok","stale") and x["value"] is not None, "Признак")
                    usable |= x["status"] == "ok"
                    require(stamp(x["event_ms"]) and stamp(x["available_ms"]) and
                            x["event_ms"] <= x["available_ms"] <= t, "Данные из будущего")
            p = row["plan"]
            if row["action"] == "plan":
                require(usable and n >= 1 and scan["coverage"]!="gap", "Попытка без данных")
                for (candidate,) in db.execute("SELECT body FROM log"):
                    previous=json.loads(candidate)
                    if previous.get("action")=="plan":
                        require(any(row[k]!=previous[k] for k in ("session","mode","idea","symbol","actor","attempt")), "Номер попытки уже занят")
                exact(p,"side entry stop target qty expires_ms")
                require(all(num(p[k]) and p[k]>0 for k in ("entry","stop","target","qty")), "Параметры плана")
                require(stamp(p["expires_ms"]) and p["expires_ms"]>t, "Срок плана")
                require((p["side"]=="long" and p["stop"]<p["entry"]<p["target"]) or
                        (p["side"]=="short" and p["stop"]>p["entry"]>p["target"]), "Стоп и цель")
            else:
                require(p is None, "План допустим только для plan")
        elif kind == "execution":
            p = parent("decision","decision")
            require(mode in ("sim1","fixture") and p["action"]=="plan", "Нет исполнимого плана SIM1")
            require(word(row["evidence_ref"]) and row["event"] in
                    ("submitted","rejected","cancelled","fill_in","fill_out","stop_seen","unconfirmed"), "Свидетельство")
            for k in ("qty","remaining","price","fee"):
                v=row[k]
                require(v is None or (num(v) and (v>=0 or k=="fee")), "Некорректное число")
            if row["event"].startswith("fill"):
                require(all(num(row[k]) and row[k]>0 for k in ("qty","price")), "Нет цены или объёма")
        else:
            p = parent("decision","decision")
            require(stamp(row["through_ms"]) and p["at_ms"]<=row["through_ms"]<=t, "Окно проверки")
            require(row["status"] in ("observed","incomplete","hypothetical") and word(row["result_ref"]), "Оценка")
            if row["status"]!="incomplete":
                require(row["through_ms"]==p["at_ms"]+p["horizon_ms"], "Нарушен заранее заданный горизонт")
        db.execute("INSERT INTO log(id,recorded_ms,body) VALUES(?,?,?)",(row["id"],time.time_ns()//1000000,body))
    return True

if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("python journal.py PATH.sqlite < events.jsonl")
    db=connect(Path(sys.argv[1]))
    for i,line in enumerate(sys.stdin,1):
        if line.strip():
            try:
                print(i, "saved" if append(db,json.loads(line)) else "duplicate",flush=True)
            except Exception as e:
                raise SystemExit(f"Строка {i}: {e}") from e

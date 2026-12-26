"""BRAIN-02. Журнал идей: только дозапись. Без сети, ключей и торговых команд.

Кривая по форме запись не принимается, но её текст остаётся в таблице rejected.
Запись с плохими данными (нет цены, устарела, из будущего) СОХРАНЯЕТСЯ,
а непригодность к сравнению вычисляет review.py.
"""
import hashlib
import json
import math
import sqlite3
import time
from pathlib import Path

RULES = "brain02-r1"
# Допуски возраста данных, мс. Предварительные, на рынке не проверены.
LIMITS = {"scalp": {"price": 2000, "oi": 15000}, "intraday": {"price": 60000, "oi": 600000}}
MODES = ("fixture", "replay", "shadow")
COMMON = "id session mode kind at_ms"
FIELDS = {
    "begin": "snapshot symbol",
    "focus_feed": "snapshot packet ticks quote",
    "roster": "source symbols",
    "snapshot": "roster source candidates rejected",
    "card": "snapshot symbol actor action style side trigger cancel target expires_ms reason needs limits versions",
    "change": "card attempt field value reason",
    "attempt": "card n entry stop qty reason",
    "fact": "attempt event qty price fee manual reason evidence_ref",
    "protection": "attempt stop qty evidence_ref",
    "model": "card model_ref through_ms result",
    "recheck": "card input verdict evidence_ref",
    "reveal": "snapshot",
}
PARENT = {"focus_feed": "snapshot", "begin": "snapshot", "snapshot": "roster", "card": "snapshot", "change": "card", "attempt": "card", "fact": "attempt",
          "protection": "attempt", "model": "card", "recheck": "card", "reveal": "snapshot"}
FACTS = ("submitted", "fill_in", "fill_out", "cancelled", "rejected", "unconfirmed")


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def exact(v, keys, where):
    need(isinstance(v, dict) and set(v) == set(keys.split()), f"{where}: нужны поля {keys}")


def word(v):
    return isinstance(v, str) and bool(v.strip())


def num(v):
    return type(v) in (int, float) and math.isfinite(v)


def pos(v):
    return num(v) and v > 0


def stamp(v):
    return type(v) is int and 0 < v < 2**63


def app_version():
    """Отпечаток кода, которым сделана запись."""
    h = hashlib.sha256()
    for name in ("journal.py", "review.py"):
        h.update((Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def with_confirmation(card, observations):
    """Select from an already received stream. Do not join a later verification."""
    need(card['kind']=='card' and 'confirmation' not in card, "Нужна исходная карточка")
    selected=None
    at=card['at_ms']
    for q in observations:
        if (not isinstance(q,dict) or q.get('symbol')!=card['symbol'] or
            not word(q.get('source')) or not pos(q.get('value')) or
            not stamp(q.get('event_ms')) or not stamp(q.get('available_ms')) or
            not q['event_ms']<=q['available_ms']<=at):
            continue
        # When several feed updates arrive together the list keeps arrival order.
        if selected and (q['event_ms'],q['available_ms'])<(selected['event_ms'],selected['available_ms']):
            continue
        selected={k:q[k] for k in ('symbol','source','value','event_ms','available_ms')}
        v=q.get('verified_ms')
        selected['verified_ms']=v if stamp(v) and q['available_ms']<=v<=at else None
    return dict(card,confirmation=selected)


def check(r):
    """Только форма записи. Смысловые нарушения не отбрасываем, их покажет разбор."""
    need(isinstance(r, dict) and r.get("kind") in FIELDS, "Неизвестный вид записи")
    k = r["kind"]
    extended = k == "card" and "confirmation" in r
    proof = k == "snapshot" and "filter_head" in r
    intent = k == "card" and "entry" in r
    exact(r, COMMON + " " + FIELDS[k] + (" confirmation" if extended else "")
          + (" entry" if intent else "") + (" filter_head" if proof else ""), k)
    if proof:
        h = r["filter_head"]
        need(r["mode"] == "fixture" and type(h) is str and len(h) == 64
             and all(c in "0123456789abcdef" for c in h), "Отпечаток опыта отбора")
    if intent:
        need(r["action"] == "idea" and r["entry"] in ("now", "wait"),
             "Намерение входа допустимо только у идеи")
    need(all(word(r[x]) for x in ("id", "session")) and r["mode"] in MODES and stamp(r["at_ms"]), "Общие поля")
    if k == "roster":
        s = r["symbols"]
        need(word(r["source"]) and isinstance(s, list) and s and all(map(word, s)) and len(set(s)) == len(s), "Состав рынка")
    elif k == "snapshot":
        need(word(r["source"]) and isinstance(r["candidates"], list) and isinstance(r["rejected"], dict), "Срез")
        need(all(word(a) and word(b) for a, b in r["rejected"].items()), "Причина отсева")
        for c in r["candidates"]:
            exact(c, "symbol reason inputs", "кандидат")
            need(word(c["symbol"]) and word(c["reason"]) and isinstance(c["inputs"], dict), "Кандидат")
            for x in c["inputs"].values():
                exact(x, "source value event_ms available_ms verified_ms", "наблюдение")
                need(word(x["source"]), "Источник наблюдения")
                if x["value"] is None:
                    need(x["event_ms"] is x["available_ms"] is x["verified_ms"] is None, "У пропуска не бывает времени")
                else:
                    need(num(x["value"]) and stamp(x["event_ms"]) and stamp(x["available_ms"])
                         and x["event_ms"] <= x["available_ms"], "Значение или время наблюдения")
                    need(x["verified_ms"] is None or (stamp(x["verified_ms"]) and x["verified_ms"] >= x["available_ms"]),
                         "Время проверки полноты")
        names = [c["symbol"] for c in r["candidates"]]
        need(len(set(names)) == len(names) and not set(names) & set(r["rejected"]), "Монета указана дважды")
    elif k == "focus_feed":
        need(r["mode"] == "fixture" and word(r["snapshot"]) and isinstance(r["packet"],dict)
             and r["packet"].get("v")==2 and isinstance(r["packet"].get("events"),list)
             and isinstance(r["ticks"],list) and 1<=len(r["ticks"])<=3
             and all(isinstance(t,dict) and stamp(t.get("local")) and stamp(t.get("exchange"))
                     and t["exchange"]<=t["local"]<=r["at_ms"] and pos(t.get("price")) for t in r["ticks"]),
             "Неполный тестовый пакет")
        q=r["quote"]
        need(q is None or isinstance(q,dict) and word(q.get("symbol")) and pos(q.get("value"))
             and stamp(q.get("available_ms")) and q["available_ms"]<=r["at_ms"], "Неверная котировка")
    elif k == "begin":
        need(word(r["symbol"]), "Нужна монета")
    elif k == "card":
        if extended and r["confirmation"] is not None:
            quote=r["confirmation"]
            exact(quote, "symbol source value event_ms available_ms verified_ms", "Цена решения")
            need(quote["symbol"]==r["symbol"] and word(quote["source"]) and pos(quote["value"]) and
                 stamp(quote["event_ms"]) and stamp(quote["available_ms"]) and
                 quote["event_ms"]<=quote["available_ms"]<=r["at_ms"], "Цена решения недоступна")
            v=quote["verified_ms"]
            need(v is None or stamp(v) and quote["available_ms"]<=v<=r["at_ms"], "Проверка из будущего")
        need(word(r["actor"]) and word(r["reason"]) and r["action"] in ("idea", "pass", "unknown"), "Автор, причина, решение")
        need(r["style"] in LIMITS and r["side"] in ("long", "short", None), "Стиль или сторона")
        for f in ("trigger", "cancel", "target"):
            exact(r[f], "text level", f)
            need(isinstance(r[f]["text"], str) and (r[f]["level"] is None or pos(r[f]["level"])), f)
        need(r["expires_ms"] is None or stamp(r["expires_ms"]), "Срок")
        need(isinstance(r["needs"], list) and all(map(word, r["needs"])), "Нужные данные")
        need(isinstance(r["limits"], dict) and all(map(pos, r["limits"].values()))
             and {"price", *r["needs"]} <= set(r["limits"]), "Допуски возраста")
        exact(r["versions"], "app rules", "версии")
        need(all(map(word, r["versions"].values())), "Версии")
    elif k == "change":
        need(r["field"] in ("trigger", "cancel", "target", "expires_ms", "stop") and word(r["reason"]), "Изменение")
        need(stamp(r["value"]) if r["field"] == "expires_ms" else pos(r["value"]), "Новое значение")
        need((r["field"] == "stop") == word(r["attempt"]), "Стоп меняется у попытки, остальное у карточки")
        need(word(r["attempt"]) or r["attempt"] is None, "Попытка")
    elif k == "attempt":
        need(type(r["n"]) is int and r["n"] > 0 and all(pos(r[x]) for x in ("entry", "stop", "qty")) and word(r["reason"]), "Попытка")
    elif k == "fact":
        need(r["event"] in FACTS and type(r["manual"]) is bool and word(r["evidence_ref"]), "Факт и свидетельство")
        need(all(r[x] is None or pos(r[x]) for x in ("qty", "price")) and (r["fee"] is None or num(r["fee"])), "Числа факта")
        need(r["reason"] is None or word(r["reason"]), "Причина")
    elif k == "protection":
        need(all(r[x] is None or pos(r[x]) for x in ("stop", "qty")) and word(r["evidence_ref"]), "Защита")
    elif k == "model":
        need(word(r["model_ref"]) and stamp(r["through_ms"]) and word(r["result"]), "Модель")
    elif k == "recheck":
        need(word(r["input"]) and r["verdict"] in ("complete", "gap") and word(r["evidence_ref"]), "Перепроверка")


def digest(prev, recorded, clock, body):
    return hashlib.sha256(f"{prev}\n{recorded}\n{clock}\n{body}".encode()).hexdigest()


class Journal:
    def __init__(self, path, clock=None):
        """clock подменяют только тесты; в записи это видно по отметке injected."""
        self.clock, self.label = clock or (lambda: time.time_ns() // 1000000), "injected" if clock else "system"
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(
            "CREATE TABLE IF NOT EXISTS log(seq INTEGER PRIMARY KEY,id TEXT UNIQUE,recorded_ms INT,clock TEXT,body TEXT,hash TEXT);"
            "CREATE TABLE IF NOT EXISTS rejected(seq INTEGER PRIMARY KEY,recorded_ms INT,why TEXT,body TEXT);"
            "CREATE TRIGGER IF NOT EXISTS no_update BEFORE UPDATE ON log BEGIN SELECT RAISE(ABORT,'append only');END;"
            "CREATE TRIGGER IF NOT EXISTS no_delete BEFORE DELETE ON log BEGIN SELECT RAISE(ABORT,'append only');END;")

    def close(self):
        self.db.close()

    def add(self, row):
        """True — записано, False — точный повтор. Иначе ValueError и копия в rejected."""
        try:
            check(row)
            body = json.dumps(row, ensure_ascii=False, allow_nan=False, sort_keys=True)
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                old = self._get(row["id"])
                if old is not None:
                    need(old == row, "Записанное не меняется, добавь новую запись")
                    return False
                self._links(row)
                last = self.db.execute("SELECT hash FROM log ORDER BY seq DESC LIMIT 1").fetchone()
                now = self.clock()
                self.db.execute("INSERT INTO log(id,recorded_ms,clock,body,hash) VALUES(?,?,?,?,?)",
                                (row["id"], now, self.label, body, digest(last[0] if last else "", now, self.label, body)))
            return True
        except ValueError as e:
            with self.db:
                self.db.execute("INSERT INTO rejected(recorded_ms,why,body) VALUES(?,?,?)",
                                (self.clock(), str(e), json.dumps(row, ensure_ascii=False, default=str)))
            raise

    def begin(self, snapshot, symbol, received_ms=None):
        """Вызывается под блокировкой HTTP-сервера. Одна отметка на пару срез + монета."""
        need(word(snapshot) and word(symbol), "Нужны срез и монета")
        snap = self._get(snapshot)
        need(snap and snap["kind"] == "snapshot", "Нет среза")
        key = "begin:" + json.dumps([snapshot, symbol], ensure_ascii=False)
        old = self._get(key)
        if old is not None:
            return old["at_ms"]
        now = self.clock() if received_ms is None else received_ms
        self.add(dict(kind="begin", session=snap["session"], mode=snap["mode"], at_ms=now,
                      id=key, snapshot=snapshot, symbol=symbol))
        return now

    def _get(self, key):
        hit = self.db.execute("SELECT body FROM log WHERE id=?", (key,)).fetchone()
        return json.loads(hit[0]) if hit else None

    def _links(self, r):
        kind = r["kind"]
        refs = [(r[PARENT[kind]], PARENT[kind])] if kind in PARENT else []
        if kind == "change" and r["attempt"]:
            refs.append((r["attempt"], "attempt"))
        for key, expected in refs:
            p = self._get(key) if word(key) else None
            need(p and p["kind"] == expected, f"Нет исходной записи {expected}")
            need((p["session"], p["mode"]) == (r["session"], r["mode"]) and p["at_ms"] <= r["at_ms"], "Чужой сеанс или время раньше исходного")
            if kind == "focus_feed":
                from focus_session import binding
                from link_m1 import select_v2
                b=binding(p); packet=r["packet"]
                need(all(packet.get(k)==b[k] for k in ("mode","source","tab")), "Чужой поток")
                need(all(e.get("stream")==b["stream"] and e.get("symbol")==b["symbol"] and e.get("tab")==b["tab"]
                         for e in packet["events"]), "Чужое событие")
                need(r["quote"] is None or r["quote"]["symbol"]==b["symbol"], "Чужая котировка")
                ticks=r["ticks"]; events=packet["events"]
                need(all(p["at_ms"]<t["local"]<=r["at_ms"] for t in ticks)
                     and all(a["local"]<z["local"] for a,z in zip(ticks,ticks[1:]))
                     and ticks[-1]["local"]==r["at_ms"], "Нарушено время наблюдения")
                selected,lost,hidden=select_v2(packet,p,{"symbol":b["symbol"],"mode":"fixture","at_ms":r["at_ms"]+1},p["at_ms"]//60000*60000)
                need(not lost and len(selected)==len(events)
                     and all(p["at_ms"]<e["tick"]["local"]<=r["at_ms"]
                             and stamp(e["tick"].get("exchange")) and e["tick"]["exchange"]<=e["tick"]["local"]
                             for e in events), "Пропуск или позднее событие")
                prior=[x for x in self.rows() if x["kind"]=="focus_feed" and x["snapshot"]==p["id"]]
                if prior:
                    old=prior[-1]
                    need(ticks[:-1]==old["ticks"] and events[:len(old["packet"]["events"])]==old["packet"]["events"],
                         "Нельзя переписать известный префикс")
                else:
                    need(len(ticks)==1,"Нет начального обновления")
                q=r["quote"]
                if q:
                    exact(q,"symbol source value event_ms available_ms verified_ms","Котировка тестового потока")
                    t=ticks[-1]
                    need(q["source"]=="synthetic-focus-observation" and q["value"]==t["price"]
                         and q["event_ms"]==t["exchange"] and q["available_ms"]==t["local"]
                         and q["verified_ms"] is None,"Котировка не соответствует обновлению")
            if kind in ("begin", "card"):
                need(r["symbol"] in [c["symbol"] for c in p["candidates"]], "Монеты нет среди кандидатов среза")
            if kind == "change" and expected == "attempt":
                need(p["card"] == r["card"], "Попытка от другой карточки")
            if kind == "recheck":
                snap = self._get(p["snapshot"])
                need(r["input"] == "confirmation" and p.get("confirmation") or any(c["symbol"] == p["symbol"] and r["input"] in c["inputs"] for c in snap["candidates"]), "Нет такого наблюдения")

    def export(self, path):
        """Переносимый файл. Последний хеш храни отдельно: без него не видно обрезанного хвоста."""
        head = ""
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            for rec, clock, body, head in self.db.execute("SELECT recorded_ms,clock,body,hash FROM log ORDER BY seq"):
                f.write(json.dumps(dict(recorded_ms=rec, clock=clock, body=body, hash=head), ensure_ascii=False) + "\n")
        return head

    def rows(self):
        return [dict(json.loads(b), _seq=s, _recorded_ms=t, _clock=c)
                for s, t, c, b in self.db.execute("SELECT seq,recorded_ms,clock,body FROM log ORDER BY seq")]


def load(path, head=None):
    """Читает экспорт и сверяет цепочку. Ни база, ни чат для этого не нужны."""
    rows, prev = [], ""
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        x = json.loads(line)
        need(digest(prev, x["recorded_ms"], x["clock"], x["body"]) == x["hash"], f"Строка {i}: цепочка нарушена")
        prev = x["hash"]
        rows.append(dict(json.loads(x["body"]), _seq=i, _recorded_ms=x["recorded_ms"], _clock=x["clock"]))
    need(head is None or head == prev, "Последний хеш не совпал: файл обрезан или заменён")
    return rows

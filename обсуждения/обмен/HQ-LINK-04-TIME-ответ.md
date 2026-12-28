# HQ-LINK-04-TIME · answered

25.12.2026 · Светочка · [Запрос №35](https://github.com/myenotshop/Crypto/pull/35) · основа `e155a16f749454eb468f93fc3294951c74fe815b`. Только синтетика на копиях. Код репозитория и форма Людочки не менялись.

**Итог.** Порядок «событие сохранено, потом решение» доказывается без сравнения часов. Сервер выдаёт квитанцию (номер строки и её хеш) только после успешного COMMIT. Вкладка вкладывает в решение последнюю квитанцию, которую получила до нажатия. Хеш нельзя узнать до записи, поэтому всё до этого номера сохранено раньше решения. Если квитанции не было, ответ «неизвестно», даже когда метки времени выглядят подходящими.

## Контрпримеры на прототипе e155a16

Событие с ценой 112 получено на T+500 мс (в B на T+1000).

| | Что происходит | Прототип показывает | Верно |
|---|---|---|---|
| A | Часы сервера перевели назад, решение получило метку T+400 | Цена неизвестна, лента пуста, `empty`, `order_uncertain=False` | Событие было раньше. Потеряно без пометки |
| B | Нажатие на T+800, событие записано на T+1000, запрос с решением дошёл на T+1200 | Цена 112, `observed_only` | В момент нажатия события ещё не было |
| C | COMMIT события идёт до T+900, решение принято сервером на T+800 и ждёт блокировку | Цена 112, `observed_only` | В момент решения запись не завершена |

В B прототип работает как описано в README: время решения там означает приём запроса. Но сам он такой случай не отличит. В C причина в том, что `_recorded_ms` берётся до INSERT и COMMIT.

**Два монотонных отсчёта тоже дают ложное «раньше»,** если сравнивать COMMIT с приёмом решения на сервере: очередь HTTP скрывает момент нажатия. Проверку Людочки я не видела, это относится только к такому правилу.

## Протокол

1. **Вкладка.** При каждой загрузке страницы новый случайный `page`. Каждый обработчик увеличивает общий счётчик `step`. Порядок внутри вкладки даёт он, а не `performance.now()`: в Chromium около 9980 из 10 000 соседних вызовов вернули одинаковое значение.
2. **Событие.** Номер `n` подряд, `step`, `performance.now()`, `timeOrigin`, `Date.now()`. Метка ставится первой строкой обработчика.
3. **Сервер.** Время приёма берётся до очереди. Квитанция уходит после COMMIT. Не прошёл COMMIT — нет квитанции.
4. **Решение.** Синхронно при нажатии замораживается строка: сколько событий вкладка видела (`seen`), последняя квитанция и её `step`, до какого номера загружен журнал (`loaded`). Повтор шлёт ту же строку. Другое содержимое с тем же ключом отклоняется.
5. **Разбор** отвечает на два вопроса отдельно: видела ли событие эта вкладка и было ли оно сохранено.

| Вывод | Условие |
|---|---|
| `available` | Вкладка видела до нажатия, и номер строки не больше номера в квитанции |
| `seen_only` | Видела, но сохранение до нажатия не доказано |
| `late` | До нажатия эта вкладка его не видела |
| `missing` | Вкладка видела событие, а в журнале его нет |
| `unknown` | Показания вкладки противоречат друг другу |

`performance.now()` нужен только для возраста цены. Если он расходится с обычными часами больше чем на 50 мс, порядок остаётся, а возраст становится неизвестным: перевод часов и сон ноутбука так не различить. Порог 50 мс предварительный.

## Проверено

| Случай | Результат |
|---|---|
| Часы на час назад или вперёд | `available`, возраст неизвестен |
| Ответ потерян после COMMIT | `seen_only`. Повтор не создаёт строку и не повышает оценку. Следующее решение уже `available` |
| Решение обогнало событие | `missing`, после прихода события `seen_only` |
| Перезагрузка вкладки | Без загрузки журнала `late`, после неё `available` |
| `kill -9` сервера, новый отсчёт часов | Старая квитанция действует |
| База откатилась, номер занят другой строкой | Хеш не совпал, квитанция недействительна |
| COMMIT не прошёл из-за читателя базы | Квитанции нет, повтор записывает |

- **13 из 13 тестов Python.** Один из них строит 400 случайных миров с задержками, потерями, повторами, перезагрузками и переводом часов. Истинный порядок знает только тест.
- **В этих мирах** 6757 решений и 206 109 пар «событие и решение» одной вкладки. Ложных `available` нет. Доказано 86 929 из 91 460 верных пар (95%), остальные честно остались неизвестными. Сравнение обычных часов ошибочно подтвердило 15 520 пар, COMMIT против приёма решения — 7839. Частоты зависят от выбранных мной задержек и к ноутбуку не относятся.
- **Настоящий Chromium 159** с HTTP на 127.0.0.1 и SQLite на диске: все 6 сценариев прошли. Перевод часов там имитирован подменой `Date.now`.
- **Намеренные поломки:** внесла в разбор и запись 8 ошибок по одной, тесты поймали все 8.

## Границы

- **Хвост старой вкладки.** Если страница закрылась, не отправив последние события, новая об этом не узнает. Поэтому после перезагрузки всегда стоит `old_page_tail_unknown`, и полнота не подтверждается.
- **Видела — значит получил код вкладки.** Вывод на экран и прочтение не доказаны.
- **Вкладке верим.** От подделки владельцем файла или изменённой страницей протокол не защищает.
- **WebSocket в Worker.** Там свой счётчик, поэтому `n` и `step` ставить в основном потоке при получении.
- **Сбой питания не проверялся.** Включён `synchronous=FULL`, испытан только `kill -9`.
- **Не проверялись** Windows, реальный сон, системный перевод часов, Firefox, живой Binance. Пара, поток и минута здесь не сверяются, это остаётся за `link_m1.py`.
- **Расход лимита** из запуска не виден. Подтверждения 90% не было, доплат и установок тоже.

## Предлагаю Людочке

1. Добавить в форму `page`, `step`, `seen` и квитанцию. Квитанцией может служить готовый `hash` журнала, если отдавать его после COMMIT.
2. Цену решения выбирать только из `available`. Для `seen_only` показывать отдельно: «видела, сохранение не доказано».
3. Метки `at_ms` и `_recorded_ms` оставить для показа, порядок по ним не решать.

## Воспроизведение

Python 3.13, Node 22, Playwright с Chromium. Сохранить пять файлов ниже в одну папку, в ней:

```
python3 -B -m unittest test_tape
node browser.cjs
```

Контрпримеры — из `tools/brain02` версии e155a16: `PYTHONPATH=. python3 -B путь/contra.py`. Успех там означает, что ошибка прототипа воспроизведена.

<details><summary>tape.py</summary>

```python
"""HQ-LINK-04-TIME. Доказательство «событие сохранено до решения» без сравнения часов."""
import hashlib, json, sqlite3, sys, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SHIFT_MS = 50  # предварительно: расхождение хода часов, после которого возраст неизвестен
FIELDS = {"event": {"kind", "page", "n", "step", "now", "origin", "wall", "data"},
          "decision": {"kind", "page", "id", "step", "now", "origin", "wall", "seen", "mark", "loaded", "choice"}}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def whole(v, low=1):
    return type(v) is int and low <= v < 2**53


def check(r):
    need(isinstance(r, dict) and isinstance(r.get("kind"), str) and set(r) == FIELDS.get(r["kind"]), "Поля")
    need(isinstance(r["page"], str) and str(uuid.UUID(r["page"])) == r["page"], "ID загрузки страницы")
    need(whole(r["step"]) and all(type(r[k]) in (int, float) and 0 <= r[k] < 2**53
                                  for k in ("now", "origin", "wall")), "Шаг или часы")
    if r["kind"] == "event":
        need(whole(r["n"]), "Номер события")
        return f"e/{r['page']}/{r['n']}"
    m = r["mark"]
    need(isinstance(r["id"], str) and 0 < len(r["id"]) <= 80 and whole(r["seen"], 0) and whole(r["loaded"], 0), "Решение")
    need(m is None or isinstance(m, dict) and set(m) == {"seq", "hash", "step"} and whole(m["seq"])
         and isinstance(m["hash"], str) and whole(m["step"]) and m["step"] < r["step"], "Квитанция не раньше нажатия")
    need(r["loaded"] <= (m["seq"] if m else 0), "Загружено больше, чем подтверждено")
    return "d/" + r["id"]


class Tape:
    def __init__(self, path, mono=time.monotonic_ns, wall=time.time_ns):
        self.mono, self.wall, self.boot, self.lock = mono, wall, str(uuid.uuid4()), threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None, timeout=0)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("CREATE TABLE IF NOT EXISTS tape(seq INTEGER PRIMARY KEY,key TEXT UNIQUE,body TEXT,"
                        "boot TEXT,recv INT,wall INT,hash TEXT)")

    def put(self, row, recv=None):
        """Квитанция возвращается только после успешного COMMIT. recv берётся до очереди."""
        recv = self.mono() if recv is None else recv
        key, body = check(row), json.dumps(row, sort_keys=True, ensure_ascii=False, allow_nan=False)
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                old = self.db.execute("SELECT seq,body FROM tape WHERE key=?", (key,)).fetchone()
                need(old is None or old[1] == body, "Ключ занят другим содержимым")
                if old is None:
                    last = self.db.execute("SELECT hash FROM tape ORDER BY seq DESC LIMIT 1").fetchone()
                    wall = self.wall()
                    h = hashlib.sha256(json.dumps([last and last[0], key, body, self.boot, recv, wall]).encode()).hexdigest()
                    self.db.execute("INSERT INTO tape(key,body,boot,recv,wall,hash) VALUES(?,?,?,?,?,?)",
                                    (key, body, self.boot, recv, wall, h))
                self.db.execute("COMMIT")
            except BaseException:
                if self.db.in_transaction:
                    self.db.execute("ROLLBACK")
                raise
            return dict(self._top(), key=key, duplicate=old is not None, recv=recv, saved=self.mono())

    def _top(self):
        seq, h = self.db.execute("SELECT seq,hash FROM tape ORDER BY seq DESC LIMIT 1").fetchone() or (0, None)
        return dict(boot=self.boot, seq=seq, hash=h)

    def state(self):
        with self.lock:
            return dict(self._top(), rows=[r["body"] for r in self._rows()])

    def _rows(self):
        return [dict(seq=s, body=json.loads(b), hash=h, recv=v, boot=o)
                for s, b, h, v, o in self.db.execute("SELECT seq,body,hash,recv,boot FROM tape ORDER BY seq")]

    def judge(self, did):
        with self.lock:
            return judge(self._rows(), did)


def judge(rows, did):
    """received: было ли событие в этой вкладке до нажатия. saved: yes / no / unknown."""
    dec = next(r for r in rows if r["body"].get("id") == did)
    d, m = dec["body"], dec["body"]["mark"]
    valid = m is not None and any(r["seq"] == m["seq"] < dec["seq"] and r["hash"] == m["hash"] for r in rows)
    out = dict(id=did, mark="ok" if valid else "none" if m is None else "invalid",
               events={}, missing=[], conflict=False, clock_shift=False, old_page_tail_unknown=False)
    have = set()
    for r in rows:
        e = r["body"]
        if e["kind"] != "event":
            continue
        own, age = e["page"] == d["page"], None
        if own:
            have.add(e["n"])
            received = e["n"] <= d["seen"]
            dm, dw = d["now"] - e["now"], d["wall"] - e["wall"]
            if received != (e["step"] < d["step"]) or e["step"] == d["step"] or e["origin"] != d["origin"] \
                    or (dm < 0 if received else dm > 0):
                out["conflict"] = True
            elif received and abs(dm - dw) > SHIFT_MS:
                out["clock_shift"] = True  # перевод часов или сон: порядок известен, возраст нет
            elif received:
                age = dm
        else:
            received = valid and r["seq"] <= d["loaded"]
            out["old_page_tail_unknown"] |= received
        saved = "yes" if valid and r["seq"] <= m["seq"] else "no" if r["seq"] > dec["seq"] else "unknown"
        verdict = "late" if not received else "available" if saved == "yes" else "seen_only"
        out["events"][f"{e['page']}/{e['n']}"] = dict(verdict=verdict, saved=saved, age_ms=age)
    out["missing"] = [n for n in range(1, d["seen"] + 1) if n not in have]
    if out["conflict"]:  # показания одной вкладки противоречат друг другу: не доказываем ничего
        for v in out["events"].values():
            v.update(verdict="unknown", age_ms=None)
    out["complete"] = not (out["missing"] or out["conflict"] or out["old_page_tail_unknown"] or out["mark"] == "invalid"
                           or any(v["verdict"] == "seen_only" for v in out["events"].values()))
    return out


class Handler(BaseHTTPRequestHandler):
    """Только стенд для проверки на 127.0.0.1."""
    def log_message(self, *a):
        pass

    def send(self, code, data, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            js = (Path(__file__).parent / "tab.js").read_bytes()
            return self.send(200, b"<!doctype html><title>t</title><script>" + js + b"</script>", "text/html")
        t = self.server.tape
        self.send(200, json.dumps(t.state() if self.path == "/state" else t.judge(self.path[7:])).encode())

    def do_POST(self):
        recv = self.server.tape.mono()
        try:
            row = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.send(200, json.dumps(self.server.tape.put(row, recv)).encode())
        except ValueError as e:
            self.send(400, json.dumps(dict(error=str(e))).encode())


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), Handler)
    srv.tape = Tape(sys.argv[1])
    print("ready", flush=True)
    srv.serve_forever()
```

</details>

<details><summary>tab.js</summary>

```js
'use strict';
// Одна загрузка страницы = новый page. Не хранить page и step в sessionStorage: его копирует дубль вкладки.
class Tab {
  constructor() { this.page = crypto.randomUUID(); this.n = this.step = this.loaded = 0; this.mark = null; this.out = new Map(); }
  stamp() { return {page: this.page, step: ++this.step, now: performance.now(), origin: performance.timeOrigin, wall: Date.now()}; }
  // Первая строка обработчика сообщения, до любых await.
  receive(data) { const e = {kind: 'event', ...this.stamp(), n: ++this.n, data}; this.out.set(e.n, JSON.stringify(e)); return e.n; }
  reply(r) { const step = ++this.step; if (r.seq && r.seq > (this.mark?.seq ?? 0)) this.mark = {seq: r.seq, hash: r.hash, step}; }
  async post(body) {
    const a = await fetch('/put', {method: 'POST', headers: {'Content-Type': 'application/json'}, body});
    if (!a.ok) throw Error((await a.json()).error);
    const r = await a.json(); this.reply(r); return r;
  }
  async flush() { for (const [n, body] of this.out) { await this.post(body); this.out.delete(n); } }
  async load() { const r = await (await fetch('/state')).json(); this.reply(r); if (this.mark?.seq === r.seq) this.loaded = r.seq; return r.rows; }
  // Синхронно в обработчике нажатия. Строка заморожена: повтор шлёт её же, новая квитанция в неё не попадает.
  press(choice) { return JSON.stringify({kind: 'decision', ...this.stamp(), id: crypto.randomUUID(), seen: this.n, mark: this.mark, loaded: this.loaded, choice}); }
}
globalThis.tab = new Tab();
```

</details>

<details><summary>test_tape.py</summary>

```python
import copy, heapq, os, random, sqlite3, tempfile, unittest, uuid
from tape import Tape, judge

H = 3600000


class Page:
    """Та же логика, что в tab.js, но часы задаёт тест."""
    def __init__(self, origin=1000):
        self.page, self.origin, self.n, self.step, self.loaded, self.mark = str(uuid.uuid4()), origin, 0, 0, 0, None

    def stamp(self, now, wall):
        self.step += 1
        return dict(page=self.page, step=self.step, now=now, origin=self.origin, wall=self.origin + now if wall is None else wall)

    def receive(self, now, wall=None):
        self.n += 1
        return dict(kind="event", **self.stamp(now, wall), n=self.n, data={})

    def reply(self, r, load=False):
        self.step += 1
        if r["seq"] > (self.mark["seq"] if self.mark else 0):
            self.mark = dict(seq=r["seq"], hash=r["hash"], step=self.step)
        if load and self.mark and self.mark["seq"] == r["seq"]:
            self.loaded = r["seq"]

    def press(self, now, wall=None):
        return dict(kind="decision", **self.stamp(now, wall), id=str(uuid.uuid4()), seen=self.n,
                    mark=copy.copy(self.mark), loaded=self.loaded, choice="pass")


class Protocol(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "t.sqlite")
        self.t = self.open()
        self.p = Page()

    def open(self):
        t = Tape(self.path)
        self.addCleanup(t.db.close)
        return t

    def one(self, d):
        r = self.t.judge(d["id"])
        return r, [v["verdict"] for v in r["events"].values()]

    def test_01_receipt_before_press(self):
        self.p.reply(self.t.put(self.p.receive(10)))
        d = self.p.press(30)
        self.t.put(d)
        r, v = self.one(d)
        self.assertEqual((v, r["complete"], list(r["events"].values())[0]["age_ms"]), (["available"], True, 20))

    def test_02_wall_back_and_forward(self):
        for shift in (-H, H):
            self.p = Page(origin=2*H)
            e = self.p.receive(10)
            self.p.reply(self.t.put(e))
            d = self.p.press(30, 2*H + 30 + shift)
            self.t.put(d)
            r = self.t.judge(d["id"])
            x = r["events"][f"{e['page']}/1"]
            self.assertEqual((x["verdict"], x["age_ms"], r["clock_shift"]), ("available", None, True))

    def test_03_commit_between_press_and_arrival(self):
        e = self.p.receive(10)
        d = self.p.press(20)            # нажатие; запрос стоит в очереди
        self.p.reply(self.t.put(e))     # событие записано после нажатия
        self.t.put(d)
        r, v = self.one(d)
        self.assertEqual((v, r["complete"]), (["seen_only"], False))
        self.assertEqual(list(r["events"].values())[0]["saved"], "unknown")

    def test_04_event_after_press_saved_before_arrival(self):
        d = self.p.press(20)
        self.t.put(self.p.receive(25))
        self.t.put(d)
        self.assertEqual(self.one(d)[1], ["late"])

    def test_05_lost_reply_and_retry_do_not_upgrade(self):
        e = self.p.receive(10)
        first = self.t.put(e)           # COMMIT был, ответ потерян
        d = self.p.press(20)
        again = self.t.put(e)
        self.assertEqual((again["duplicate"], again["seq"], again["hash"]), (True, first["seq"], first["hash"]))
        self.p.reply(again)
        self.t.put(d)
        before = self.t.judge(d["id"])
        self.assertTrue(self.t.put(d)["duplicate"])
        self.assertEqual(self.t.judge(d["id"]), before)
        self.assertEqual(self.one(d)[1], ["seen_only"])
        with self.assertRaises(ValueError):
            self.t.put(dict(d, mark=self.p.mark, step=self.p.step + 1))
        d2 = self.p.press(40)
        self.t.put(d2)
        self.assertEqual(self.one(d2)[1], ["available"])

    def test_06_decision_overtakes_event(self):
        e, d = self.p.receive(10), self.p.press(20)
        self.t.put(d)
        self.assertEqual(self.t.judge(d["id"])["missing"], [1])
        self.t.put(e)
        r, v = self.one(d)
        self.assertEqual((v, r["missing"], list(r["events"].values())[0]["saved"]), (["seen_only"], [], "no"))

    def test_07_reload(self):
        self.p.reply(self.t.put(self.p.receive(10)))
        self.p.receive(11)              # не отправлено, страница умерла
        q = Page(origin=5000)
        d = q.press(1)
        self.t.put(d)
        self.assertEqual(self.one(d)[1], ["late"])
        q.reply(self.t.state(), load=True)
        d = q.press(3)
        self.t.put(d)
        r, v = self.one(d)
        self.assertEqual((v, r["old_page_tail_unknown"], r["complete"]), (["available"], True, False))

    def test_08_server_restart_monotonic_restarts(self):
        self.p.reply(self.t.put(self.p.receive(10), recv=10**15))
        self.t.db.close()
        self.t = self.open()
        d = self.p.press(20)
        self.t.put(d, recv=5)           # монотонные часы нового процесса «раньше» старых
        self.assertEqual(self.one(d)[1], ["available"])

    def test_09_database_rolled_back(self):
        self.p.reply(self.t.put(self.p.receive(10)))
        self.t.db.execute("DELETE FROM tape")
        self.t.put(Page().receive(1))   # тот же номер строки занят другой записью
        d = self.p.press(20)
        self.t.put(d)
        r = self.t.judge(d["id"])
        self.assertEqual((r["mark"], r["missing"], r["complete"]), ("invalid", [1], False))
        self.assertNotIn("available", [v["verdict"] for v in r["events"].values()])

    def test_10_failed_commit_gives_no_receipt(self):
        e = self.p.receive(10)
        other = sqlite3.connect(self.path, isolation_level=None)
        self.addCleanup(other.close)
        other.execute("BEGIN")
        other.execute("SELECT count(*) FROM tape").fetchone()  # читатель не даёт завершить COMMIT
        with self.assertRaises(sqlite3.OperationalError):
            self.t.put(e)
        other.execute("ROLLBACK")
        self.assertEqual(self.t.state()["seq"], 0)
        self.assertFalse(self.t.put(e)["duplicate"])

    def test_11_equal_monotonic_mark(self):
        a = self.p.receive(10)
        self.p.reply(self.t.put(a))
        d = self.p.press(10)
        self.t.put(d)
        self.t.put(self.p.receive(10))
        self.assertEqual(self.one(d)[1], ["available", "late"])

    def test_12_contradictions(self):
        self.p.reply(self.t.put(self.p.receive(10)))
        for change in (dict(now=5), dict(origin=1001), dict(seen=0)):
            d = dict(self.p.press(20), **change)
            self.t.put(d)
            r, v = self.one(d)
            self.assertEqual((v, r["conflict"], r["complete"]), (["unknown"], True, False), change)
        d = self.p.press(20)
        for bad in (dict(d, mark=dict(d["mark"], step=d["step"])), dict(d, loaded=99), dict(d, extra=1),
                    dict(d, now=float("nan")), dict(d, page="x"), dict(d, kind=[])):
            with self.assertRaises(ValueError):
                self.t.put(bad)

    def test_13_random_worlds(self):
        total = dict(decisions=0, pairs=0, truly=0, available=0, false=0, wall_false=0, mono_false=0)
        for seed in range(400):
            for k, v in world(seed).items():
                total[k] += v
        print("\n", total)
        self.assertEqual(total["false"], 0)
        self.assertGreater(total["available"], 0)
        self.assertGreater(total["wall_false"], 0)
        self.assertGreater(total["mono_false"], 0)


def world(seed):
    """Истинное время знает только тест. Протокол видит часы со сдвигом, ходом и переводами."""
    R, now, shift, free = random.Random(seed), [0.0], [0.0], 0.0
    tape = Tape(":memory:", mono=lambda: int(now[0]*1000), wall=lambda: int((now[0] + shift[0])*1000))
    heap, tie, page, alive = [], 0, Page(R.uniform(0, 1000)), {}
    born, drift, epoch = 0.0, R.uniform(.9999, 1.0001), 0
    committed, received, pressed, saved_mono, wall_saved, wall_arrived, sent = {}, {}, {}, {}, {}, {}, {}

    def at(t, *what):
        nonlocal tie
        tie += 1
        heapq.heappush(heap, (t, tie, what))
    delay = lambda: R.expovariate(1/20) + (R.random() < .1)*R.uniform(0, 300)
    clock = lambda: (round((now[0] - born)*drift, 1), max(0, 10**6 + now[0] + shift[0]))
    for kind, step in (("tick", 25), ("press", 90), ("reload", 700), ("restart", 900), ("jump", 300)):
        t = 0
        while (t := t + R.expovariate(1/step)) < 1500:
            at(t, kind)
    while heap:
        now[0], _, (kind, *a) = heapq.heappop(heap)
        if kind in ("tick", "press"):
            row = page.receive(*clock()) if kind == "tick" else page.press(*clock())
            key = f"{row['page']}/{row['n']}" if kind == "tick" else row["id"]
            (received if kind == "tick" else pressed)[key] = (now[0], page.page)
            sent[key] = row
            at(now[0], "send", key, page, 0)
        elif kind == "send" and a[1] is page and a[0] not in alive and a[2] < 8:
            at(now[0] + delay(), "arrive", a[0], page)
            at(now[0] + 150, "send", a[0], page, a[2] + 1)
        elif kind == "arrive":
            wall_arrived.setdefault(a[0], now[0] + shift[0])
            free = max(free, now[0]) + R.expovariate(1/8)
            at(free, "commit", *a, epoch, int(now[0]*1000))
        elif kind == "commit" and a[2] == epoch:
            r = tape.put(sent[a[0]], a[3])
            if not r["duplicate"]:
                committed[a[0]], saved_mono[a[0]], wall_saved[a[0]] = now[0], (tape.boot, r["saved"], a[3]), now[0] + shift[0]
            if R.random() > .15:
                at(now[0] + delay(), "reply", r, a[1], a[0], False)
        elif kind == "reply" and a[1] is page:
            page.reply(a[0], a[3])
            alive[a[2]] = True
        elif kind == "reload":
            page, born = Page(R.uniform(0, 1000)), now[0]
            at(now[0] + delay(), "state", page)
        elif kind == "state":
            at(now[0] + delay(), "reply", tape.state(), a[0], "state", True)
        elif kind == "restart":
            tape.boot, epoch, free = str(uuid.uuid4()), epoch + 1, now[0]
        elif kind == "jump":
            shift[0] += R.choice((-1, 1))*R.uniform(20, 400)
    out = dict(decisions=0, pairs=0, truly=0, available=0, false=0, wall_false=0, mono_false=0)
    rows = tape._rows()
    for did, (t, pg) in pressed.items():
        if did not in committed:
            continue
        out["decisions"] += 1
        r = judge(rows, did)
        assert not r["conflict"] and r["mark"] != "invalid", (seed, r)
        for n in r["missing"]:
            assert f"{pg}/{n}" not in committed and received[f"{pg}/{n}"][0] <= t
        for key, v in r["events"].items():
            before = committed[key] <= t
            assert v["saved"] == "unknown" or (v["saved"] == "yes") == before, (seed, key)
            own = received[key][1] == pg
            if own:
                assert (v["verdict"] != "late") == (received[key][0] <= t), (seed, key)
            fact = before and (not own or received[key][0] <= t)
            out["pairs"] += own
            out["truly"] += fact and own
            out["available"] += v["verdict"] == "available" and own
            out["false"] += v["verdict"] == "available" and not fact
            if own:
                (b1, s, _), (b2, _, arrived) = saved_mono[key], saved_mono[did]
                out["wall_false"] += wall_saved[key] < wall_arrived[did] and not fact
                out["mono_false"] += b1 == b2 and s < arrived and not fact
    tape.db.close()
    return out


if __name__ == "__main__":
    unittest.main()
```

</details>

<details><summary>browser.cjs</summary>

```js
'use strict';
// Настоящий Chromium, HTTP на 127.0.0.1 и SQLite на диске. node browser.cjs
const {chromium} = require('playwright'), {spawn} = require('child_process'), assert = require('assert');
const fs = require('fs'), os = require('os'), path = require('path');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tape-')), port = 18042, url = `http://127.0.0.1:${port}/`;
const start = () => new Promise((ok, no) => {
  const p = spawn('python3', ['-B', path.join(__dirname, 'tape.py'), path.join(dir, 't.sqlite'), port], {stdio: ['ignore', 'pipe', 'inherit']});
  p.stdout.once('data', () => ok(p)); p.once('exit', c => no(Error('server ' + c)));
});
(async () => {
  let srv = await start();
  const b = await chromium.launch(), page = await b.newPage();
  const judge = async id => (await fetch(url + 'judge/' + id)).json();
  const verdicts = r => Object.values(r.events).map(e => e.verdict);
  const press = () => page.evaluate(() => (globalThis.d = tab.press('pass'), d));
  const send = d => page.evaluate(d => tab.post(d), d);
  try {
    await page.goto(url);
    await page.evaluate(() => { tab.receive({price: 112}); return tab.flush(); });
    let d = await press(); await send(d);
    let r = await judge(JSON.parse(d).id);
    assert.deepEqual([verdicts(r), r.complete], [['available'], true]);
    assert(Object.values(r.events)[0].age_ms >= 0); console.log('1 квитанция до нажатия: available');

    await page.route('**/put', async x => { await x.fetch(); await x.abort(); }, {times: 1});
    assert.equal(await page.evaluate(() => { tab.receive({price: 98}); return tab.flush().then(() => 'ok', () => 'lost'); }), 'lost');
    d = await press(); await page.evaluate(() => tab.flush()); await send(d);
    assert.equal((await send(d)).duplicate, true);
    r = await judge(JSON.parse(d).id); assert.deepEqual(verdicts(r), ['available', 'seen_only']);
    d = await press(); await send(d);
    r = await judge(JSON.parse(d).id); assert.deepEqual(verdicts(r), ['available', 'available']);
    console.log('2 ответ потерян после COMMIT: seen_only, повтор не повышает, следующее решение available');

    await page.evaluate(() => { tab.receive({price: 111}); });
    d = await press(); await send(d);
    r = await judge(JSON.parse(d).id); assert.deepEqual([r.missing, r.complete], [[3], false]);
    await page.evaluate(() => tab.flush());
    r = await judge(JSON.parse(d).id); assert.deepEqual(verdicts(r), ['available', 'available', 'seen_only']);
    console.log('3 решение обогнало событие: missing, затем seen_only');

    await page.evaluate(() => { const real = Date.now; Date.now = () => real() - 3600000; });
    d = await press(); await send(d);
    r = await judge(JSON.parse(d).id);
    assert.deepEqual([verdicts(r), r.clock_shift, Object.values(r.events)[2].age_ms], [Array(3).fill('available'), true, null]);
    console.log('4 Date.now назад на час: порядок сохранён, возраст неизвестен');

    srv.removeAllListeners('exit'); const dead = new Promise(ok => srv.once('exit', ok)); srv.kill('SIGKILL'); await dead; srv = await start();
    d = await press(); await send(d);
    r = await judge(JSON.parse(d).id); assert.deepEqual([r.mark, verdicts(r)], ['ok', Array(3).fill('available')]);
    console.log('5 kill -9 сервера: старая квитанция действует');

    const old = await page.evaluate(() => [tab.page, performance.timeOrigin]);
    await page.reload();
    const fresh = await page.evaluate(() => [tab.page, performance.timeOrigin]);
    assert(old[0] !== fresh[0] && old[1] !== fresh[1]);
    d = await press(); await send(d);
    r = await judge(JSON.parse(d).id); assert.deepEqual([verdicts(r), r.mark], [Array(3).fill('late'), 'none']);
    await page.evaluate(() => tab.load()); d = await press(); await send(d);
    r = await judge(JSON.parse(d).id);
    assert.deepEqual([verdicts(r), r.old_page_tail_unknown, r.complete], [Array(3).fill('available'), true, false]);
    console.log('6 перезагрузка: без загрузки журнала late, после неё available с неизвестным хвостом');
    const same = await page.evaluate(() => { let k = 0, a = performance.now(); for (let i = 0; i < 10000; i++) { const z = performance.now(); k += z === a; a = z; } return k; });
    console.log(`7 равных соседних performance.now: ${same} из 10000, Chromium ${b.version()}`);
  } finally { await b.close(); srv.removeAllListeners('exit'); srv.kill(); }
})().catch(e => { console.error(e); process.exit(1); });
```

</details>

<details><summary>contra.py</summary>

```python
"""Контрпримеры на прототипе e155a16. Запускать из tools/brain02 с PYTHONPATH=."""
import threading
from test_focus_session import Integrated, T


class Contra(Integrated):
    def show(self, name):
        c = self.state(self.s0)["cards"][0]
        q = c["confirmation"]
        print(name, "| цена", q and q["value"], "| лента", [e["status"] for e in c["report"]["timeline"]],
              "|", c["report"]["coverage"], "| order_uncertain", c["report"].get("order_uncertain"))
        return c

    def test_a_wall_back(self):
        self.s0 = self.select()
        self.now = T+500; self.update(self.s0)
        self.now = T+400                      # часы перевели назад на 1 с, на деле прошло 900 мс
        self.card(self.s0)
        c = self.show("A. часы назад       ")
        self.assertIsNone(c["confirmation"])

    def test_b_http_queue(self):
        self.s0 = self.select()
        pressed = T+800
        self.now = T+1000; self.update(self.s0)  # получено и записано после нажатия
        self.now = T+1200                     # запрос дошёл только сейчас
        self.card(self.s0, pressed_ms=pressed)
        c = self.show("B. очередь HTTP     ")
        self.assertEqual(c["confirmation"]["value"], 112)

    def test_c_slow_commit(self):
        self.s0 = self.select()
        self.now = T+500
        j, busy, sampled = self.s.journal, [], threading.Event()
        def clock():
            if threading.current_thread() is not busy[0]:
                sampled.set()                 # второй запрос взял время до блокировки
            return self.now
        def trace(sql):
            if sql == "COMMIT" and not busy:
                busy.append(threading.current_thread())
                j.clock, self.now = clock, T+800
                self.other = threading.Thread(target=self.card, args=(self.s0,)); self.other.start()
                assert sampled.wait(5)
                self.now = T+900              # COMMIT события завершится только теперь
        j.db.set_trace_callback(trace)
        self.update(self.s0)
        self.other.join()
        j.db.set_trace_callback(None)
        c = self.show("C. медленный COMMIT ")
        self.assertEqual(c["confirmation"]["value"], 112)


for name in dir(Integrated):
    if name.startswith("test_"):
        setattr(Contra, name, None)
del Integrated
if __name__ == "__main__":
    import unittest
    unittest.main()
```

</details>

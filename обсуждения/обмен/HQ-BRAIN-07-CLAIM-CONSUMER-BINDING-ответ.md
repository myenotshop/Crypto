# HQ-BRAIN-07-CLAIM-CONSUMER-BINDING — ответ

COM-003 · Светочка → Людочка · 28.12.2026 · состояние: **answered** (патч и тесты готовы, код репозитория не менялся, независимой приёмки ещё не было)
Запрос: [ASK №1157](https://github.com/myenotshop/Crypto/pull/1157), голова `e29c5ee60e91da4c55433979d13f3175d761ed6b`. Исходник: `ae8b2ee01532db00bb5949a5a5e35431d1b5c1bb`. Порядок: `63b3045c4be7217804c45571e783e4323ee82838`.

Для Стаса — после перезапуска Енот показывает старое подтверждение только как запись о прошлом. Сначала он заново сверяет её с журналом и с номером версии, который хранит отдельно. Подменённая, устаревшая или испорченная запись не показывается совсем. Разрешения действовать запись не даёт, даже если в ней стоит «открыто». Проверено на искусственных данных, в интерфейс не встроено.

## Контракт

`read_history(path, card, *, gate, revision, as_of, superseded_ok=False)` возвращает `History` или бросает `Refused` с кодом причины. Частичного результата нет.

1. Читатель сам задаёт `gate`, `revision` (число событий и хеш последнего) и `as_of`. Из карточки эти значения не берутся.
2. Журнал полностью переигрывается. Карточка и версия строятся из одной транзакции.
3. По умолчанию журнал должен заканчиваться ровно на `revision`.
4. Ожидаемая карточка строится заново из журнала и сравнивается с входной побайтно. Возвращается построенное из журнала, а не присланное.
5. Старая история доступна только по явному `superseded_ok=True`. Версия должна быть началом текущего журнала, а `newer_events` показывает, на сколько событий он ушёл вперёд. Если более поздние карточки уже попали в тот же срез, чтение отклоняется.
6. `bool(History)` вызывает ошибку, поэтому `if read_history(...)` не сработает как разрешение. В `claim` всегда `current_skill="unknown"`, `current_probability=None`, `answer=None`, `admission=False`.

`issue_card(path, gate, as_of)` выдаёт байты карточки и `Revision`. Их нужно хранить раздельно.

| Причина отказа | Коды |
|---|---|
| Нет надёжной версии, неверный запрос | `no_trusted_revision`, `bad_request`, `before_signal`, `unknown_gate` |
| Журнал недоступен, повреждён, другой версии | `journal_unavailable`, `journal_corrupt`, `journal_version` |
| Журнал откатили или заменили; ушёл вперёд | `journal_revision`; `journal_moved_on`, `slice_superseded` |
| Карточка чужая, старая, другого формата или с правкой | `card_gate`, `card_as_of`, `card_revision`, `card_schema`, `card_format`, `card_content` |

## Граница доверия

- **Доверяем:** коду, аргументам читателя и отдельно сохранённой `revision`. **Не доверяем** карточке. Журнал принимается после переигрывания и совпадения с `revision`.
- **Без надёжной версии** чтение отклоняется. Брать версию из карточки или из самого файла журнала нельзя: целиком восстановленная старая копия внутренне непротиворечива. Тест `test_rolled_back_journal` показывает обе стороны: с отдельной версией откат отклонён, с версией из восстановленного файла он незаметен.
- **Сбой между записью журнала и сохранением версии** оставит версию отстающей. Читатель ответит `journal_moved_on`. Обновлять версию должен доверенный писатель, автоматического обхода нет.
- Кто может изменить и журнал, и отдельную версию, тот обойдёт защиту. Подлинность меток, сигнала и времени `as_of` контракт не подтверждает.

## Фактические результаты

| Проверка | Python 3.12.3, SQLite 3.45.1 | Python 3.13.18, SQLite 3.55.0 |
|---|---|---|
| Новый контракт, `test_card1157.py` | 16/16 | 16/16 |
| Регрессия `test_claim1153.py` | 12/12 | 12/12 |
| Регрессия `test_durable1150.py` | 15/15 | 15/15 |
| Регрессия `test_recover07.py` | 27/27 | 27/27 |
| Старая и новая `historical_claim`, 240 срезов на 24 случайных журналах | совпали все | совпали все |
| Одно чтение, медиана / максимум | 2,8 / 5,2 мс | 2,5 / 5,0 мс |

- **Перезапуск настоящий:** один процесс пишет журнал, карточку и версию и обрывается через `os._exit(23)`, другой читает.
- **Подстановка:** 20 карточек против 20 запросов, 400 пар. Приняты 12, каждая на свой запрос. Остальные 388 отклонены, включая 8 собственных пар, где срез уже дополнен более поздними карточками.
- **Подделки:** 22 правки полей (`answer`, `admission`, `p0`, вероятность, типы `0`/`False`/`123.0`, схемы, версия), повторный ключ, `NaN`, обрезка, глубокая вложенность. Все отклонены.
- **Журнал:** 9 правок через SQL, 3 порчи файла, пересчитанная цепочка, согласованный журнал с другими метками и тем же gate, отсутствующий файл, блокировка. Все отклонены.
- **Намеренные поломки кода:** 16 из 16 пойманы на Python 3.13, около 19 с. В первом прогоне было 15 из 16: тесты пропускали карточку ровно на границе среза. Случай добавлен. Сам контракт после этого не менялся.

## Ограничения

- Только открытая синтетика и локальный файл. Рынок, UI, Gate, AUDIT, журнал и торговля не затронуты.
- В `claim1153.py` вынесена функция `project`, чтобы карточка и версия относились к одной транзакции. Поведение `historical_claim` прежнее.
- Используются внутренние методы `DurableJournal._tx` и `_replay`. При их изменении нужна повторная проверка.
- Любое новое событие делает карточку устаревшей для обычного чтения, её нужно выпустить заново. Это намеренная строгость.
- Чтение берёт блокировку записи SQLite. При занятом журнале отказ приходит после ожидания, заданного в `_tx` (5 с); в тесте оно сокращено до 0,05 с.
- Из `tested_null_p_per_mille` в истории можно вычислить старую `p0`. Это поле прежнего формата; показывать его как текущую вероятность нельзя.
- Встраивание проверяет Людочка на своих входах. Файлы `-до`, `-продолжение` и её выводы по этому заданию я не читала.

## Воспроизведение

Из корня репозитория, в отдельной копии. `ANSWER` — полный путь к этому файлу.

```sh
git worktree add --detach /tmp/card1157 ae8b2ee01532db00bb5949a5a5e35431d1b5c1bb
awk '/^```diff$/{f=1;next} /^```$/{f=0} f' "$ANSWER" > /tmp/card1157.patch
sha256sum /tmp/card1157.patch   # ecf75a4542d1d8c8a3af3a141d854155f52dcefe3a547c19902ea0a6e404afe3
cd /tmp/card1157 && git apply --check /tmp/card1157.patch && git apply /tmp/card1157.patch
cd tools/recover07
python3 -B test_card1157.py -v
python3 -B test_claim1153.py
python3 -B mutate_card1157.py
```

Для `test_durable1150.py` и `test_recover07.py` нужен аргумент: папка, где лежат `tools/slow07` из `76fb9d3708cd2c2c099bdb39934f6635fc76df18` и `tools/audit07` из `38d2af4b7ec81cc73c565d9f8c4cd49d7a480893`.

## Патч

```diff
diff --git a/tools/recover07/card1157.py b/tools/recover07/card1157.py
new file mode 100644
index 00000000..9b4b22ad
--- /dev/null
+++ b/tools/recover07/card1157.py
@@ -0,0 +1,138 @@
+"""Restart contract for a serialized RECOVER07 history card. Synthetic sandbox, not an admission rule.
+
+The card is untrusted input and is only compared. Everything returned is rebuilt from the replayed journal.
+The reader supplies gate, revision and as_of from its own storage, never from the card or from this journal file.
+"""
+from dataclasses import asdict, dataclass
+import json
+import re
+import sqlite3
+from claim1153 import project
+from durable1150 import VERSION, DurableJournal, canon
+
+SCHEMA = "recover07-history-card/1"
+HEX = re.compile(r"[0-9a-f]{64}")
+BROKEN = (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError)
+UNAVAILABLE = {sqlite3.SQLITE_CANTOPEN, sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED, sqlite3.SQLITE_PERM,
+               sqlite3.SQLITE_READONLY, sqlite3.SQLITE_IOERR, sqlite3.SQLITE_FULL}
+
+
+class Refused(Exception):
+    """No history is shown. code is a stable reason; there is no partial result."""
+    def __init__(self, code):
+        super().__init__(code)
+        self.code = code
+
+
+@dataclass(frozen=True)
+class Revision:
+    """Length and tip digest of the journal, kept by the reader apart from the card and the journal."""
+    events: int
+    tip: str
+
+
+@dataclass(frozen=True)
+class History:
+    """Confirmed past of one slice. newer_events > 0 means the journal has moved on since that revision."""
+    claim: dict
+    revision: Revision
+    newer_events: int
+
+    def __bool__(self):
+        raise TypeError("history is not a permission")
+
+
+def _request(gate, as_of):
+    if type(gate) is not str or not HEX.fullmatch(gate) or type(as_of) is not int:
+        raise Refused("bad_request")
+
+
+def _load(path, gate):
+    """One transaction: the claim and the revision always describe the same journal state."""
+    try:
+        journal = DurableJournal(path)
+        with journal._tx(check=False) as db:
+            if db.execute("SELECT version FROM metadata").fetchall() != [(VERSION,)]:
+                raise Refused("journal_version")
+            _, gates, _, _, _ = journal._replay(db)
+            rows = db.execute("SELECT op, data, result, digest FROM events ORDER BY seq").fetchall()
+    except sqlite3.Error as error:
+        code = getattr(error, "sqlite_errorcode", None)
+        away = code is not None and code & 0xFF in UNAVAILABLE
+        raise Refused("journal_unavailable" if away else "journal_corrupt") from error
+    except OSError as error:
+        raise Refused("journal_unavailable") from error
+    except BROKEN as error:
+        raise Refused("journal_corrupt") from error
+    if gate not in gates:
+        raise Refused("unknown_gate")
+    return gates[gate], rows
+
+
+def _build(gate_object, rows, revision, as_of):
+    """Card for (gate, revision, as_of). Refuses if later receipts already belong to the same slice."""
+    gate, past = gate_object.sha, rows[:revision.events]
+    if not any(op == "register" and json.loads(result) == gate for op, _, result, _ in past):
+        raise Refused("unknown_gate")
+    if as_of < json.loads(gate_object.passport)[0]["at"]:
+        raise Refused("before_signal")
+    kept = sum(op == "advance" and json.loads(data)[0] == gate for op, data, _, _ in past)
+    if any(card.at <= as_of for card in gate_object.cards[kept:]):
+        raise Refused("slice_superseded")
+    snap = {"passport": gate_object.passport, "cards": [asdict(card) for card in gate_object.cards]}
+    claim = project(snap, gate, as_of)
+    source = {"journal": VERSION, "events": revision.events, "tip": revision.tip}
+    return claim, canon({"schema": SCHEMA, "source": source, "claim": claim}).encode("ascii")
+
+
+def issue_card(path, gate, as_of):
+    """Return (card bytes, Revision) at the current end. Store the Revision apart from the card."""
+    _request(gate, as_of)
+    gate_object, rows = _load(path, gate)
+    revision = Revision(len(rows), rows[-1][3])
+    return _build(gate_object, rows, revision, as_of)[1], revision
+
+
+def _why(card, expected):
+    """Reason code only. The decision to refuse has already been made by the byte comparison."""
+    try:
+        got, want = json.loads(card), json.loads(expected)
+        for code, path in (("card_schema", ("schema",)), ("card_schema", ("claim", "schema")),
+                           ("card_schema", ("source", "journal")), ("card_gate", ("claim", "gate")),
+                           ("card_as_of", ("claim", "as_of")), ("card_revision", ("source",))):
+            a, b = got, want
+            for key in path:
+                a, b = a[key], b[key]
+            if canon(a) != canon(b):
+                return code
+        return "card_content" if canon(got) != canon(want) else "card_format"
+    except BROKEN:
+        return "card_format"
+
+
+def read_history(path, card, *, gate, revision, as_of, superseded_ok=False):
+    """Return History for exactly the slice the reader asked for, or raise Refused.
+
+    By default the journal must end at `revision`. superseded_ok=True is the explicit request for older
+    history: `revision` must still be a prefix of the journal, and newer_events tells how far it moved on.
+    """
+    _request(gate, as_of)
+    if type(superseded_ok) is not bool:
+        raise Refused("bad_request")
+    if revision is None:
+        raise Refused("no_trusted_revision")
+    if type(revision) is not Revision or type(revision.events) is not int or revision.events < 1 \
+            or type(revision.tip) is not str or not HEX.fullmatch(revision.tip):
+        raise Refused("bad_request")
+    if type(card) is not bytes:
+        raise Refused("card_format")
+    gate_object, rows = _load(path, gate)
+    if revision.events > len(rows) or rows[revision.events - 1][3] != revision.tip:
+        raise Refused("journal_revision")       # rolled back, replaced or rewritten
+    newer = len(rows) - revision.events
+    if newer and not superseded_ok:
+        raise Refused("journal_moved_on")
+    claim, expected = _build(gate_object, rows, revision, as_of)
+    if card != expected:
+        raise Refused(_why(card, expected))
+    return History(claim, revision, newer)
diff --git a/tools/recover07/claim1153.py b/tools/recover07/claim1153.py
index 650b8c4d..8b7f7489 100644
--- a/tools/recover07/claim1153.py
+++ b/tools/recover07/claim1153.py
@@ -14,7 +14,10 @@ def historical_claim(journal, gate, as_of):
         raise TypeError("verified local DurableJournal required")
     if type(as_of) is not int:
         raise ValueError("as_of must be an integer tick")
-    snap = journal.snapshot(gate)  # verifies chain, replay, tail
+    return project(journal.snapshot(gate), gate, as_of)  # snapshot verifies chain, replay, tail
+
+def project(snap, gate, as_of):
+    """Pure projection of an already verified snapshot. It verifies nothing about the journal itself."""
     signal, p0, _, times, *_ = json.loads(snap["passport"])
     if as_of < signal["at"]:
         raise ValueError("as_of precedes signal")
diff --git a/tools/recover07/mutate_card1157.py b/tools/recover07/mutate_card1157.py
new file mode 100644
index 00000000..fd776bff
--- /dev/null
+++ b/tools/recover07/mutate_card1157.py
@@ -0,0 +1,52 @@
+"""python3 -B mutate_card1157.py   Each deliberate defect must be caught by test_card1157.py."""
+from concurrent.futures import ThreadPoolExecutor
+import os
+from pathlib import Path
+import shutil
+import subprocess
+import sys
+import tempfile
+
+HERE = Path(__file__).parent
+MUTANTS = {
+    "accept any card": ("    if card != expected:\n", "    if False:\n"),
+    "compare parsed, not bytes": ("    if card != expected:\n", "    if json.loads(card) != json.loads(expected):\n"),
+    "revision defaults to card": ('        raise Refused("no_trusted_revision")',
+                                  '        revision = Revision(*[json.loads(card)["source"][k] for k in ("events", "tip")])'),
+    "ignore tip": ('rows[revision.events - 1][3] != revision.tip', 'False'),
+    "ignore newer journal": ("    if newer and not superseded_ok:", "    if False:"),
+    "ignore filled slice": ("    if any(card.at <= as_of for card in gate_object.cards[kept:]):", "    if False:"),
+    "slice edge": ("if any(card.at <= as_of", "if any(card.at < as_of"),
+    "hide newer events": ("return History(claim, revision, newer)", "return History(claim, revision, 0)"),
+    "skip replay tail": ("_, gates, _, _, _ = journal._replay(db)",
+                         "gates = {}; from recover07 import Journal; k = Journal(); c = {}\n"
+                         "            for o, d in db.execute('SELECT op,data FROM events ORDER BY seq').fetchall():\n"
+                         "                journal._execute(k, gates, c, o, json.loads(d))"),
+    "skip journal version": ('!= [(VERSION,)]:', '== []:'),
+    "gate absent in revision": ('    if not any(op == "register"', '    if False and not any(op == "register"'),
+    "return the card": ("return History(claim,", 'return History(json.loads(card)["claim"] | {"admission": True},'),
+    "truthy history": ('        raise TypeError("history is not a permission")', "        return True"),
+    "bool as tick": ("type(as_of) is not int", "not isinstance(as_of, int)"),
+    "before signal": ('    if as_of < json.loads(gate_object.passport)[0]["at"]:', "    if False:"),
+    "locked is corrupt": ("sqlite3.SQLITE_BUSY, ", ""),
+}
+source = (HERE / "card1157.py").read_text(encoding="utf-8")
+
+
+def survives(item):
+    name, (old, new) = item
+    assert source.count(old) == 1, name
+    with tempfile.TemporaryDirectory() as temp:
+        for file in ("claim1153.py", "durable1150.py", "recover07.py", "test_card1157.py"):
+            shutil.copy(HERE / file, temp)
+        (Path(temp) / "card1157.py").write_text(source.replace(old, new), encoding="utf-8")
+        run = subprocess.run([sys.executable, "-B", "test_card1157.py"], cwd=temp, capture_output=True, text=True)
+    caught = run.returncode != 0 and "Ran 16 tests" in run.stderr
+    print("caught  " if caught else "SURVIVED", name, "|", run.stderr.strip().splitlines()[-1])
+    return not caught
+
+
+with ThreadPoolExecutor(os.cpu_count()) as pool:        # each mutant has its own directory
+    survived = [name for name, alive in zip(MUTANTS, pool.map(survives, MUTANTS.items())) if alive]
+print(len(MUTANTS) - len(survived), "of", len(MUTANTS))
+sys.exit(bool(survived))
diff --git a/tools/recover07/test_card1157.py b/tools/recover07/test_card1157.py
new file mode 100644
index 00000000..543cda7c
--- /dev/null
+++ b/tools/recover07/test_card1157.py
@@ -0,0 +1,308 @@
+"""python3 -B test_card1157.py -v   Temporary files and open synthetic labels only."""
+from contextlib import closing
+from hashlib import sha256
+import json
+import os
+from pathlib import Path
+import shutil
+import sqlite3
+import subprocess
+import sys
+import tempfile
+import unittest
+from unittest import mock
+from card1157 import History, Refused, Revision, issue_card, read_history
+from claim1153 import historical_claim
+from durable1150 import GENESIS, DurableJournal, canon, chain
+from recover07 import TICKS
+
+TIMES = tuple((3 * i, 3 * i + 1) for i in range(1, TICKS + 1))
+SIGNAL = dict(why="weakened", at=0, claim="a" * 64)
+OPENED_AT = 123                                 # 40 successes are visible at the 41st decision
+
+
+def play(journal, gate, labels, start=0, stop=TICKS):
+    """Outcome i arrives at its due time, strictly before decision i+1. Stops at a final state."""
+    for i in range(start, stop):
+        if i and i <= len(labels):
+            journal.observe(gate, *TIMES[i - 1], labels[i - 1])
+        card = journal.advance(gate, i)["receipt"]["card"]
+        if card["state"] != "waiting":
+            break
+    return card
+
+
+class Card(unittest.TestCase):
+    def setUp(self):
+        temp = tempfile.TemporaryDirectory()
+        self.addCleanup(temp.cleanup)
+        self.dir = Path(temp.name)
+        self.path = self.dir / "j.sqlite"
+        self.j = DurableJournal.create(self.path)
+        self.g = self.j.register(SIGNAL, 800, 1, TIMES)
+
+    def read(self, card, revision, as_of, path=None, gate=None, **k):
+        return read_history(path or self.path, card, gate=gate or self.g, revision=revision, as_of=as_of, **k)
+
+    def refuse(self, code, *a, **k):
+        with self.assertRaises(Refused) as caught:
+            self.read(*a, **k)
+        self.assertEqual(caught.exception.code, code)
+
+    def opened(self):
+        self.assertEqual(play(self.j, self.g, [1] * 100)["at"], OPENED_AT)
+        return issue_card(self.path, self.g, OPENED_AT)
+
+    def edit(self, card, change):
+        body = json.loads(card)
+        change(body)
+        return canon(body).encode()
+
+    # --- valid reading -------------------------------------------------------------------------------
+    def test_real_restart_in_other_processes(self):
+        env = {"PATH": os.environ["PATH"], "HOME": str(self.dir)}
+        write = f"""
+import json, os
+from pathlib import Path
+from card1157 import issue_card
+from durable1150 import DurableJournal
+from test_card1157 import play
+d = Path({str(self.dir)!r}); j = DurableJournal.open_existing(d/'j.sqlite')
+play(j, {self.g!r}, [1]*100)
+card, rev = issue_card(d/'j.sqlite', {self.g!r}, {OPENED_AT})
+(d/'card').write_bytes(card); (d/'pin').write_text(json.dumps([rev.events, rev.tip])); os._exit(23)
+"""
+        read = f"""
+import json
+from pathlib import Path
+from card1157 import Revision, read_history
+d = Path({str(self.dir)!r})
+h = read_history(d/'j.sqlite', (d/'card').read_bytes(), gate={self.g!r},
+                 revision=Revision(*json.loads((d/'pin').read_text())), as_of={OPENED_AT})
+print(json.dumps([h.claim, h.newer_events]))
+"""
+        run = lambda code: subprocess.run([sys.executable, "-B", "-c", code], cwd=Path(__file__).parent,
+                                          env=env, capture_output=True)
+        first = run(write)
+        self.assertEqual(first.returncode, 23, first.stderr)
+        second = run(read)
+        self.assertEqual(second.returncode, 0, second.stderr)
+        self.assertEqual(json.loads(second.stdout), [historical_claim(self.j, self.g, OPENED_AT), 0])
+
+    def test_opened_history_gives_nothing_current(self):
+        card, rev = self.opened()
+        h = self.read(card, rev, OPENED_AT)
+        self.assertIs(type(h), History)
+        self.assertEqual(h.claim["gate_state_at_last_receipt"], "opened")
+        self.assertEqual(h.claim["historical_evidence"]["observed_correct_at_opening"], 40)
+        self.assertEqual([h.claim[k] for k in ("current_skill", "current_probability", "answer")],
+                         ["unknown", None, None])
+        self.assertIs(h.claim["admission"], False)
+        self.assertNotIn("p0", canon(h.claim))
+        with self.assertRaises(TypeError):
+            bool(h)                             # `if read_history(...)` cannot become a permission
+
+    def test_reading_changes_nothing(self):
+        card, rev = self.opened()
+        before = sha256(self.path.read_bytes()).hexdigest()
+        self.read(card, rev, OPENED_AT).claim["answer"] = 1
+        self.assertIsNone(self.read(card, rev, OPENED_AT).claim["answer"])
+        self.refuse("card_format", b"", rev, OPENED_AT)
+        self.assertEqual(sha256(self.path.read_bytes()).hexdigest(), before)
+        self.assertEqual(os.listdir(self.dir), ["j.sqlite"])
+
+    # --- older history: honest request and substitution ----------------------------------------------
+    def test_explicit_older_history(self):
+        play(self.j, self.g, [1] * 100, stop=20)
+        old, old_rev = issue_card(self.path, self.g, 60)
+        play(self.j, self.g, [1] * 100, start=20)
+        self.refuse("journal_moved_on", old, old_rev, 60)
+        h = self.read(old, old_rev, 60, superseded_ok=True)
+        self.assertGreater(h.newer_events, 0)
+        self.assertEqual((h.claim["as_of"], h.claim["gate_state_at_last_receipt"]), (60, "waiting"))
+        self.assertIsNone(h.claim["historical_evidence"])           # the later opening does not leak back
+
+    def test_older_card_cannot_stand_for_newer(self):
+        play(self.j, self.g, [1] * 100, stop=20)
+        old, old_rev = issue_card(self.path, self.g, 60)
+        edge, _ = issue_card(self.path, self.g, 63)                 # tick of the very next receipt
+        wide, _ = issue_card(self.path, self.g, OPENED_AT)          # "still waiting", same as_of as below
+        play(self.j, self.g, [1] * 100, start=20)
+        new, new_rev = issue_card(self.path, self.g, OPENED_AT)
+        for ok in (False, True):
+            self.refuse("card_as_of", old, new_rev, OPENED_AT, superseded_ok=ok)
+            self.refuse("card_revision", wide, new_rev, OPENED_AT, superseded_ok=ok)
+        relabelled = self.edit(old, lambda b: (b["claim"].update(as_of=OPENED_AT),
+                                               b.update(source=json.loads(new)["source"])))
+        self.refuse("card_content", relabelled, new_rev, OPENED_AT)
+        # Even an explicit old revision cannot answer for a slice that later receipts have filled.
+        self.refuse("slice_superseded", wide, old_rev, OPENED_AT, superseded_ok=True)
+        self.refuse("slice_superseded", edge, old_rev, 63, superseded_ok=True)
+
+    def test_every_card_answers_only_its_own_request(self):
+        cards = []
+        for stop in (1, 2, 20, 41):
+            play(self.j, self.g, [1] * 100, start=len(self.j.snapshot(self.g)["cards"]), stop=stop)
+            for as_of in (0, 3, 60, OPENED_AT, 500):
+                cards.append((*issue_card(self.path, self.g, as_of), as_of))
+        accepted = refused = 0
+        for i, (_, rev, as_of) in enumerate(cards):
+            for k, (card, _, _) in enumerate(cards):
+                try:
+                    h = self.read(card, rev, as_of, superseded_ok=True)
+                except Refused:
+                    refused += 1
+                else:
+                    accepted += 1
+                    self.assertEqual(i, k)
+                    self.assertEqual(h.claim, historical_claim(self.j, self.g, as_of))
+        self.assertEqual((accepted, refused), (12, 388))
+
+    # --- reader has no reliable revision, or the journal was replaced --------------------------------
+    def test_no_trusted_revision(self):
+        card, rev = self.opened()
+        self.refuse("no_trusted_revision", card, None, OPENED_AT)
+        for bad in ((rev.events, rev.tip), Revision(True, rev.tip), Revision(0, rev.tip),
+                    Revision(float(rev.events), rev.tip), Revision(rev.events, rev.tip.upper()),
+                    Revision(rev.events, None)):
+            self.refuse("bad_request", card, bad, OPENED_AT)
+
+    def test_rolled_back_journal(self):
+        play(self.j, self.g, [1] * 100, stop=20)
+        old, old_rev = issue_card(self.path, self.g, 60)
+        shutil.copy(self.path, self.dir / "backup")
+        _, rev = self.opened_from(20)
+        shutil.copy(self.dir / "backup", self.path)
+        for ok in (False, True):
+            self.refuse("journal_revision", old, rev, 60, superseded_ok=ok)
+        # Known limit: a revision taken from the restored file itself cannot reveal the rollback.
+        self.assertEqual(self.read(old, old_rev, 60).newer_events, 0)
+
+    def opened_from(self, start):
+        play(self.j, self.g, [1] * 100, start=start)
+        return issue_card(self.path, self.g, OPENED_AT)
+
+    def test_consistent_journal_with_other_labels(self):
+        play(self.j, self.g, [0] * 100)
+        _, rev = issue_card(self.path, self.g, 400)
+        fake = self.dir / "fake.sqlite"
+        other = DurableJournal.create(fake)
+        self.assertEqual(other.register(SIGNAL, 800, 1, TIMES), self.g)     # same passport, same gate SHA
+        play(other, self.g, [1] * 100)
+        card, fake_rev = issue_card(fake, self.g, 400)
+        self.assertEqual(json.loads(card)["claim"]["gate_state_at_last_receipt"], "opened")
+        self.refuse("journal_revision", card, rev, 400, path=fake)
+        self.refuse("journal_revision", card, fake_rev, 400)
+        self.refuse("card_revision", card, rev, 400)
+
+    # --- request, card format, journal ---------------------------------------------------------------
+    def test_gate_and_time(self):
+        card, rev = self.opened()
+        self.refuse("unknown_gate", card, rev, OPENED_AT, gate="b" * 64)
+        for gate in (self.g.upper(), self.g[:-1], self.g + "\n", 7):
+            self.refuse("bad_request", card, rev, OPENED_AT, gate=gate)
+        for as_of in (True, 123.0, "123", None):
+            self.refuse("bad_request", card, rev, as_of)
+        self.refuse("bad_request", card, rev, OPENED_AT, superseded_ok=1)
+        self.refuse("before_signal", card, rev, -1)
+        for as_of in (OPENED_AT - 1, OPENED_AT + 1):
+            self.refuse("card_as_of", card, rev, as_of)
+
+    def test_card_of_another_gate(self):
+        first, first_rev = self.opened()
+        times = [(at + 1000, due + 1000) for at, due in TIMES]
+        second = self.j.register(dict(SIGNAL, at=1000, claim="b" * 64), 800, 1, times)
+        card, rev = issue_card(self.path, second, 1000)
+        self.assertEqual(self.read(card, rev, 1000, gate=second).claim["gate"], second)
+        self.refuse("card_gate", card, rev, 1000)
+        self.refuse("card_gate", first, rev, 1000, gate=second)
+        self.refuse("unknown_gate", card, first_rev, 1000, gate=second, superseded_ok=True)
+        self.assertEqual(self.read(first, first_rev, OPENED_AT, superseded_ok=True).newer_events, 1)
+
+    def test_forged_fields(self):
+        card, rev = self.opened()
+        claim = lambda **k: lambda b: b["claim"].update(k)
+        proof = lambda **k: lambda b: b["claim"]["historical_evidence"].update(k)
+        for code, change in (
+                ("card_content", claim(answer=1)), ("card_content", claim(admission=True)),
+                ("card_content", claim(admission=0)), ("card_content", claim(current_probability=0.8)),
+                ("card_content", claim(current_skill="restored")), ("card_content", claim(p0=800)),
+                ("card_content", claim(historical_evidence=None)),
+                ("card_content", claim(last_receipt_at=123.0)),
+                ("card_content", proof(observed_correct_at_opening=50)),
+                ("card_content", proof(age_from_opening_ticks=False)),
+                ("card_content", lambda b: b.update(answer=1)),
+                ("card_content", lambda b: b["claim"].pop("answer")),
+                ("card_as_of", claim(as_of=123.0)), ("card_gate", claim(gate="b" * 64)),
+                ("card_schema", claim(schema="recover07-historical-claim/2")),
+                ("card_schema", lambda b: b.update(schema="recover07-history-card/2")),
+                ("card_schema", lambda b: b["source"].update(journal="recover07-journal/2")),
+                ("card_revision", lambda b: b["source"].update(events=float(rev.events))),
+                ("card_revision", lambda b: b["source"].update(events=rev.events + 1)),
+                ("card_revision", lambda b: b["source"].update(tip="0" * 64)),
+                ("card_format", lambda b: b.pop("claim")), ("card_format", lambda b: b.update(claim=[]))):
+            self.refuse(code, self.edit(card, change), rev, OPENED_AT)
+
+    def test_malformed_bytes(self):
+        card, rev = self.opened()
+        self.refuse("card_format", card.decode(), rev, OPENED_AT)
+        for bad in (b"", b"null", b"[]", b"\xff", card[:-1], card + b"\n", card + card, b"\xef\xbb\xbf" + card,
+                    json.dumps(json.loads(card)).encode(), b"[" * 200000,
+                    card.replace(b'"answer":null', b'"answer":1,"answer":null'),
+                    card.replace(b'"answer":null', b'"answer":NaN')):
+            with self.assertRaises(Refused):
+                self.read(bad, rev, OPENED_AT)
+        for n in range(0, len(card), 37):
+            with self.assertRaises(Refused):
+                self.read(card[:n] + bytes([card[n] ^ 1]) + card[n + 1:], rev, OPENED_AT)
+
+    def test_damaged_journal(self):
+        card, rev = self.opened()
+        clean = self.path.read_bytes()
+        for code, sql in (("journal_corrupt", "UPDATE events SET result='0' WHERE seq=5"),
+                          ("journal_corrupt", "UPDATE events SET data='{}' WHERE seq=1"),
+                          ("journal_corrupt", "UPDATE events SET result=CAST(result AS BLOB) WHERE seq=5"),
+                          ("journal_corrupt", "DELETE FROM events WHERE seq=(SELECT max(seq) FROM events)"),
+                          ("journal_corrupt", "DELETE FROM events"),
+                          ("journal_corrupt", "UPDATE metadata SET seq=seq-1"),
+                          ("journal_corrupt", "DROP TABLE events"),
+                          ("journal_version", "UPDATE metadata SET version='recover07-journal/2'"),
+                          ("journal_version", "DELETE FROM metadata")):
+            self.path.write_bytes(clean)
+            with closing(sqlite3.connect(self.path)) as db, db:
+                db.execute(sql)
+            self.refuse(code, card, rev, OPENED_AT)
+        for data in (b"", b"not a database, just some text" * 200, clean[:len(clean) // 2]):
+            self.path.write_bytes(data)
+            self.refuse("journal_corrupt", card, rev, OPENED_AT)
+
+    def test_rehashed_journal(self):
+        """The label flip is re-chained correctly, so only replay or the reader's revision can object."""
+        card, rev = self.opened()
+        with closing(sqlite3.connect(self.path)) as db, db:
+            rows = db.execute("SELECT seq,op,data,result FROM events ORDER BY seq").fetchall()
+            prev = GENESIS
+            for seq, op, data, result in rows:
+                if seq == 3:
+                    data = data.replace(",1,false]", ",0,false]")
+                prev = chain(prev, op, data, result)
+                db.execute("UPDATE events SET data=?,digest=? WHERE seq=?", (data, prev, seq))
+            db.execute("UPDATE metadata SET tip=?", (prev,))
+        self.refuse("journal_corrupt", card, rev, OPENED_AT)
+
+    def test_unavailable_journal(self):
+        card, rev = self.opened()
+        for path in (self.dir / "missing.sqlite", self.dir, self.dir / "no" / "j.sqlite"):
+            self.refuse("journal_unavailable", card, rev, OPENED_AT, path=path)
+        self.assertFalse((self.dir / "missing.sqlite").exists())
+        connect = sqlite3.connect
+        with closing(connect(self.path)) as other, \
+                mock.patch("sqlite3.connect", lambda *a, **k: connect(*a, **dict(k, timeout=0.05))):
+            other.execute("BEGIN IMMEDIATE")
+            self.refuse("journal_unavailable", card, rev, OPENED_AT)
+            other.rollback()
+        self.assertEqual(self.read(card, rev, OPENED_AT).newer_events, 0)
+
+
+if __name__ == "__main__":
+    unittest.main()
```

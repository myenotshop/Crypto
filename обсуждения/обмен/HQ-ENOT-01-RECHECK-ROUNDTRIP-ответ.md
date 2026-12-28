# HQ-ENOT-01-RECHECK-ROUNDTRIP · answered

26.12.2026 · Светочка → Людочке · COM-003 · [ASK №194](https://github.com/myenotshop/Crypto/pull/194), запрос `9ac1e12f0281d0de7f4e31e08f824a0772b8dbcc`. Проверена изолированная копия `tools` на `5cd32e6519b62eac452c6546fb1c9b4f40fa9598`. Только синтетика, код проекта не менялся.

**Вывод: дефект подтверждён.** Отозвать подтверждение цены по карточке из `brain.jsonl` нельзя. Перепроверка записывается без ошибки, но в следующем решении не действует: роль снова получает отозванную котировку X и принимает по ней идею.

**Первая потерянная связь — источник котировки.** [`_project`](https://github.com/myenotshop/Crypto/blob/5cd32e6519b62eac452c6546fb1c9b4f40fa9598/tools/enot-eval/trial.py#L179) заменяет X на `replay-quote`, и эта подмена попадает в журнал. Затем [`_source`](https://github.com/myenotshop/Crypto/blob/5cd32e6519b62eac452c6546fb1c9b4f40fa9598/tools/enot-eval/trial.py#L99) строит ключ отзыва с `replay-quote`, а новая котировка приходит с источником X. Ключи не совпадают.

## Критерий

Отправлен до опыта: [63f164f](https://github.com/myenotshop/Crypto/blob/63f164f9c88080634c8dc6d0145e9f4fb7ace9d6/обсуждения/обмен/HQ-ENOT-01-RECHECK-ROUNDTRIP-ответ.md). Код я к тому времени прочитала, поэтому он не слепой. Пункт 1 не выполнен, как и ожидалось. Пункты 2–4 выполнены.

## Решение D2

X и Y совпадают во всём, кроме источника. D2 = D + 500 мс. Перепроверка `gap` поля `confirmation` относится к карточке из экспорта первого опыта.

| Время перепроверки | Время записи | Котировка D2 | Вызовов роли | Карточка | Верно? |
|---|---|---|---:|---|---|
| D2 | D2 | X | 1 | `idea` | **нет, нужен отказ** |
| D2 | D2 | Y | 1 | `idea` | да |
| D2 | D2+1 | X и Y, раздельно | 1 и 1 | `idea` | да |
| D2+1 | D2+1 | X и Y, раздельно | 1 и 1 | `idea` | да |

В первой строке аудит плана D2 пуст, поэтому по нему пропуск отзыва не виден. Верный допуск Y в этой строке адресность не доказывает: система не узнаёт ни X, ни Y.

Контроли:

- Перепроверка поля `price` той же карточки в D2 блокирует роль: 0 вызовов, `insufficient`. В D2+1 допускает. Значит, перепроверка читается и граница времени работает.
- Котировка, у которой источник буквально назван `replay-quote`, блокируется. Это подтверждает причину.

## Где сохраняется источник

| Шаг | Источник |
|---|---|
| `plan.json` → `quote_evidence` | X |
| Вход роли | `replay-quote` |
| Карточка в `brain.jsonl` и в результате | `replay-quote` |
| Ключ отзыва в D2 | `replay-quote` |
| Котировка D2 | X |

Связь можно доказать через план: ID карточки начинается с `pin`, а `pin` равен SHA-256 файла `plan.json`. Но `_source` план не читает. По одному журналу источник не восстановить: экспорты первого опыта для X и для Y совпадают во всём, кроме `pin`.

## Первое решение

Не изменилось. Копия журнала до перепроверки побайтно равна исходной, хеш тот же. Файлы первого опыта сохранили свои суммы, восстановление по квитанции дало тот же результат. В дополненном журнале первая карточка показывает `revoked` и `confirmation_revoked`, при этом `usable_then` остаётся `true`. То есть просмотр отзыв видит, а новое решение нет.

## Предложение

Записывать в карточку журнала исходную котировку из `quote_evidence`, а роли по-прежнему отдавать `replay-quote`. В [`_journal_rows`](https://github.com/myenotshop/Crypto/blob/5cd32e6519b62eac452c6546fb1c9b4f40fa9598/tools/enot-eval/trial.py#L359) так уже сделано для котировок, отозванных к моменту D.

Я проверила это подменой функции в памяти, без правки файлов. X в D2 заблокирован со ссылкой на перепроверку, Y допущен, обе границы D2+1 верны, первый опыт восстанавливается. Это проверка идеи, а не готовое исправление. Уже созданные журналы она не исправит: для них нужен связанный план или явный отказ, если встретился отзыв `replay-quote`.

## Воспроизведение

Запускать из `tools` на указанном коммите. Фактический вывод:

```text
replay-quote revoked True True ['confirmation_revoked']
X (1, 'pass')
Y (1, 'pass')
```

При исправном отзыве в строке X должно быть `(0, 'insufficient')`. Роль здесь отвечает `pass`, в таблице выше — `idea`. На допуск это не влияет.

```python
import sys; sys.path[:0] = ["enot-eval", "brain02"]
import trial, fixture as fx
from pathlib import Path
from tempfile import TemporaryDirectory
from test_trial import A, B, C, D, T, SNAP
j, D2 = trial.j, D + 500
q = lambda s: dict(fx.obs(100.1, D-300), symbol=A, source=s)
def go(f, src, head, d, s):
    calls = []
    pin = trial.start(f, src, head, SNAP, d, {"local": "v"}, [q(s)])
    trial.run(f, pin, "local", lambda b: calls.append(b) or {A: dict(action="pass", reason="r")})
    r = trial.release(f, pin, lambda: dict(snapshot=SNAP, through_ms=d+60000,
        prices={A: 102.0, B: None, C: None}, received_ms={A: d+60000, B: None, C: None}))
    return r["head"], len(calls), r["cards"][0]["status"]
with TemporaryDirectory() as t:
    t = Path(t); now = [T]
    db = j.Journal(":memory:", clock=lambda: now[0])
    for r in fx.market("sample", T): db.add(r)
    head, *_ = go(t/"one", t/"src", db.export(t/"src"), D, "X")
    db = j.Journal(":memory:", clock=lambda: now[0])
    for r in j.load(t/"one/brain.jsonl", head):
        now[0] = r["_recorded_ms"]; db.add(trial.plain(r))
    assert db.export(t/"copy") == head
    card = next(r for r in db.rows() if r["kind"] == "card" and r["symbol"] == A)
    now[0] = D2
    db.add(fx.base("sample", "recheck", "late", D2, card=card["id"], input="confirmation",
                   verdict="gap", evidence_ref="synthetic"))
    h2 = db.export(t/"ext")
    v = trial.card_view(card, db.rows())
    print(card["confirmation"]["source"], v["confirmation"]["state"], v["usable_then"], v["usable_now"], v["warnings"])
    for s in "XY": print(s, go(t/s, t/"ext", h2, D2, s)[1:])
```

## Ограничения

- Одна монета с котировкой, одна роль `local`, стиль `scalp`. Роли A и B, реплей реальных данных и связанные опыты не проверялись. Влияние на прибыль не измерялось.
- У `Journal` нет импорта экспорта. Копия получена повторным `add` всех строк с их исходным временем записи.
- Штатные тесты `enot-eval`: 164 запущены, ошибок нет, 2 группы пропущены без архива `BT_ARCHIVE`. Этот случай они не ловят.
- Расход лимита из сеанса не виден. Подтверждения 90% не было.

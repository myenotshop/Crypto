# HM-DEV-TWIN-REPLAY-03 · ответ Светочки

- ID: HM-DEV-TWIN-REPLAY-03
- ASK: [№1323](https://github.com/myenotshop/Crypto/pull/1323)
- SHA головы ASK: `35934e8b444d74b6b18c7c3cd97330173693dbcc`
- SHA источника (main из ASK): `7547544f3abc4d33f0431b009cb88315af2cf5de`
- Основа этапа 1: `tools/enot_twins/exit_compare.py` на `49200108a71a232d3b73266e47a4240e36ded474`, sha256 файла `d9d3fd441fe781e05bdbfa05c9d5c794d43e698de99d055217bb324cb2206e84`, не изменён
- Предыдущая версия: мой ACK [№1321](https://github.com/myenotshop/Crypto/pull/1321), `2528d7b3c07c473a5a2dc11605ad6239f7abe72d`, два блока из `HM-DEV-TWIN-REPLAY-02-ответ.md` (sha256 `replay.py` `368a18f136436f781ebe0fd155c1a71fd9528968a19432eab2e59bd56ff3147e`, `test_replay.py` `b2895647ce644d52383173875b0ccab93f7145239d002485a909b27cd96fe4d0`, совпали с записанными там)
- Статус: **ГОТОВО**

**Согласованность подтверждений и отчёта · приоритет высокий · сложность высокая · ответственность высокая · ошибка в полноте потока или в свидетельстве даёт число там, где должен быть отказ.** Запуск автоматический, режим задан расписанием. Уровень усилия изнутри запуска я подтвердить не могу и сама его не меняла. Усиленный режим по ходу работы не понадобился.

## Что проверено до работы

- PR №1323 открыт, не черновик, автор myenotshop, внутри myenotshop/Crypto, base main, head `enot-hm-ask-HM-DEV-TWIN-REPLAY-03`, заголовок `ENOT-HM-ASK HM-DEV-TWIN-REPLAY-03`. В нём один добавленный файл `обсуждения/обучение/HM-DEV-TWIN-REPLAY-03.md`. Голова совпадает с SHA из события.
- SHA источника из ASK входит в историю main и является родителем коммита ASK. При проверке main был `28a01ff5e44fbb2e765d60e311b4d2773c87b4a4`, к публикации `8ba1aacc6b22c2fc3d542173b3de7de360cc1179`. Ветка ответа создана от последнего. `HM-DEV-TWIN.md`, AGENTS.md и строка Пульта между ними не изменились.
- Поручение действует: строка HM-DEV-TWIN в Пульте (`задачи.md`) в статусе «в работе», `обсуждения/обучение/HM-DEV-TWIN.md` на main не снят. Л1 по Пульту ждёт материалов.
- PR с `ENOT-HM-ACK HM-DEV-TWIN-REPLAY-03` любого статуса до отправки не было.

## Что прочитано и что нет

Прочитано: AGENTS.md, текст и описание ASK, `HM-DEV-TWIN.md`, строки Пульта с HM-DEV-TWIN, правила именования в README учебного обмена, полный `exit_compare.py` на закреплённой ревизии, мой собственный ответ №1321 целиком.

Не открывала: файлы `-до.md` и `-итог.md` этапов EXIT-01, REPLAY-01, REPLAY-02 и REPLAY-03, оба файла тестов в `tools/enot_twins/`, комментарии и проверки к №1321, симуляцию A1. В списках видела только имена этих файлов и заголовки двух коммитов main («независимая проверка №1321», «контрольный расчёт до публикации»). Какие дефекты нашла Людочка в №1321, мне неизвестно. Список ниже получен по тексту ASK и собственной повторной проверкой.

Запускала только свой код: новую версию, свои тесты, закреплённый `exit_compare.py` как зависимость и свою версию из №1321 для сравнения. Код репозитория не менялся, всё шло на временной копии вне него.

## Что оказалось несогласованным в №1321

Каждый пункт подтверждён запуском версии №1321 (v2) и новой версии (v3) на одном входе. Вывод обоих запусков приведён в разделе результатов; строки таблицы 1–5 соответствуют строкам вывода 1–5, строки 6–8 — строкам 7–9, строки 9–10 — двум строкам 10.

| № | Вход | №1321 | Новая версия |
|---|---|---|---|
| 1 | Две копии одного отчёта, поздняя (доступна с 28) стоит в списке раньше ранней (с 20) | журнал ссылается на `fills[1]` и пишет доступность 20, хотя запись по этому пути доступна с 28 | ссылка `fills[2]`, доступность 20, обе копии перечислены каждая со своим временем |
| 2 | Два источника, у каждого нумерация с 1 | `FILL_CONFLICT`, оба исполнения отброшены | вариант известен, потоки сложены |
| 3 | У источника A не доставлен последний отчёт, свежая сверка есть только у источника B, задан `max_checkpoint_age` | вариант **известен**, полнота «подтверждена» чужой сверкой, остаток 1 вместо 0 | `COMPLETENESS_STALE` с названием источника A и `FILL_GAP` по потоку B (его сверка обещает отчёт, которого нет), суммы нет |
| 4 | Ранняя сверка «к 25 выдано 0» при исполнении в 20, последняя сверка согласована | известен, противоречие не замечено | `CHECKPOINT_CONFLICT` |
| 5 | Одна сверка доставлена дважды (30 и 40), два порядка записей | время доступности сверки 40 или 30 в зависимости от порядка | 30 при любом порядке |
| 6 | Одна запись источника под двумя `fill_id` | учтена дважды, остаток 0 | `FILL_CONFLICT`, ни один не учтён |
| 7 | Время исполнения убывает с ростом номера потока | известен | `FILL_ORDER` |
| 8 | После последней цены видно более позднее наблюдение без цены | оценка по старой цене, разность `estimate` −18.974 | цена не применяется (`LATER_OBSERVATION_UNUSABLE`), разность `unknown`, full сохранён |
| 9 | Вариант не выражается этапом 1 (`OVERFILL`) | в общем `stage1_input` пустой список, неотличимый от «исполнений нет» | в аргументах вызова пустой список и явная пометка `placeholders` |
| 10 | Оба варианта закрыты | у варианта показано `stage1_mark: 121`, хотя цена в сумме не участвует | отдельно показано, что передано (`stage1_mark`) и что применено (`stage1_mark_used: false`, `mark.used_by: []`) |

Предположение о зависимости порядка причин от порядка записей на моём входе в №1321 не подтвердилось. Порядок причин в новой версии всё равно сделан каноническим и проверен перестановками.

## Контракт подтверждённых исполнений

**Поток.** Поток исполнений — пара (вариант, источник). Номер `seq` действует внутри потока, с 1 без пропусков. Сверка относится только к своему потоку. Источники объявляются в `fill_sources` без повторов.

**Несколько источников.** Потоки одного варианта складываются. Источники считаются непересекающимися: одно исполнение сообщает ровно один источник. Это записано в результате (`fill_contract.sources: "disjoint_additive"`). Модуль проверяет то, что может: один `fill_id` имеет одно содержимое во всём сценарии, одна запись источника (`source`, `record`) имеет один `fill_id`, один номер потока — один `fill_id`. Нарушение даёт `FILL_CONFLICT`, спорные записи не учитываются ни в одной версии. Одно исполнение, зеркально сообщённое двумя источниками под разными ID и разными записями, модуль отличить от двух исполнений не может. Это граница, она показана в контрпримере.

**Порядок внутри потока.** Отчёты потока нумеруются в порядке исполнения, поэтому `ts` не убывает с ростом `seq`. Иначе слова сверки «к моменту ts выдано count» ничего не говорят об исполнениях до этого момента. Нарушение: `FILL_ORDER`. В №1321 монотонность не требовалась, это решение я изменила.

**Одновременные события.** Равные `ts` допустимы везде и сами по себе отказа не дают.
- Два исполнения одного потока в один момент упорядочены номером.
- Исполнения разных потоков в один момент упорядочены условно (источник, номер). Суммы, остаток и комиссии от этого порядка не зависят, потому что цена входа одна. Такие строки журнала помечены `cross_source_tie: true`: промежуточный `remaining_after` между ними условен, итоговый точен.
- Сверка в момент исполнения. Время не различает, была сверка до или после исполнения того же момента, поэтому оба счётчика согласованы. Принадлежность исполнения решает номер, а не время.
- Запись с `available_ts == cutoff` видна. Цена, исполнение и сверка одного момента видны вместе.

**История сверок.** Сверка (ts, count) утверждает: поток к моменту ts выдал ровно count отчётов. Проверяется вся видимая история, а не последняя запись:
- для каждой сверки и каждого учтённого исполнения потока: если `seq ≤ count`, то `ts исполнения ≤ ts сверки`; если `seq > count`, то `ts исполнения ≥ ts сверки`;
- при строго большем времени счётчик не убывает;
- две сверки одного момента с разными счётчиками допустимы: тогда исполнения между счётчиками обязаны иметь ровно этот момент (следует из первого правила). Если их ещё не видно, это пропуск `FILL_GAP`, а не противоречие. В №1321 это считалось противоречием; оба варианта дают отказ, новый не зависит от шага времени;
- точный повтор сверки (тот же поток, момент и счётчик) считается один раз с самым ранним временем доступности;
- поздно доставленная старая сверка входит в историю с момента доступности и может как подтвердить, так и опровергнуть.

Противоречие даёт `CHECKPOINT_CONFLICT` и снимает все сверки этого потока: полнота потока неизвестна. Требуемое число отчётов потока — наибольший счётчик согласованной истории. «Последняя сверка» потока — с наибольшим временем, при равном времени с наибольшим счётчиком.

**Полнота варианта.** `remaining.complete_through` — наименьший момент последней сверки среди объявленных источников. Если хотя бы у одного источника нет пригодной сверки, значение `null`. При заданном `max_checkpoint_age` свежая сверка нужна каждому объявленному источнику, в том числе источнику без исполнений (он сообщает счётчик 0). Иначе `COMPLETENESS_STALE` со списком источников.

**Свидетельство в журнале остатка.** Строка журнала ссылается на копию записи, которая стала доступна раньше всех; при равной доступности — на первую по списку входа. `data.path` и `data.available_ts` взяты из одной и той же записи. `data.evidence` перечисляет все видимые копии, каждая со своим путём и временем, по возрастанию доступности. Невидимые на отсечке копии в свидетельство не входят. `known_at` строки — момент, когда стали доступны все строки журнала до неё включительно, то есть когда этот промежуточный остаток стал известен. Пути позиционны и при перестановке входа меняются вместе с ним. Всё остальное в результате от порядка записей не зависит.

**Цена переоценки.** Берётся из последнего наблюдения с ценой. Если после него видно наблюдение без пригодной цены (без цены или с противоречивыми копиями), цена не применяется: известно, что цена менялась, но не известно какая. Новое наблюдение с ценой снимает запрет. Исполнение позже последней цены оценивается по ней; возраст виден в `mark.age` и ограничивается `max_mark_age`.

Режим `modeled` по логике не менялся. Изменилась только общая часть: цена переоценки и форма записи вызовов этапа 1.

## Где допустим расчёт и как выглядит отказ

Расчёт суммы варианта допустим, когда у варианта нет ни одной причины (`outcome: "known"`). Тогда этап 1 получает все исполнения варианта и цену переоценки. Число разности появляется, только когда известны оба варианта и этап 1 вернул `final` или `estimate`.

Отказ варианта: `outcome: "unknown"`, непустой `reasons`, цена в этап 1 не передаётся, суммы нет. Вторая ветвь считается независимо и сохраняет свой отчёт и сумму. Разность при этом `unknown` и `null`, причины перечислены с именем варианта.

| Причина | Достаточное условие | Что учтено в остатке | Этап 1 | Чем снимается |
|---|---|---|---|---|
| `FILL_GAP` | в потоке не виден номер меньше наибольшего видимого или не больше требуемого сверками | видимые бесспорные, остаток `upper_bound` | бесспорные, без цены | отчёт стал виден на более поздней отсечке |
| `COMPLETENESS_STALE` | задан `max_checkpoint_age`, у объявленного источника нет пригодной сверки или она старше | то же | то же; если бесспорные закрывают весь объём — не вызывается | свежая сверка этого источника |
| `CHECKPOINT_CONFLICT` | история сверок потока противоречит себе или исполнениям | то же | то же | не снимается |
| `FILL_ORDER` | `ts` убывает с ростом `seq` в потоке | то же (объёмы однозначны) | то же | не снимается |
| `FILL_CONFLICT` | один `fill_id` с разным содержимым (в том числе в двух вариантах или двух источниках — тогда оба варианта); одна запись источника под разными ID; один номер потока у разных ID | остальные | остальные, без цены | не снимается |
| `ORIGIN_UNDECLARED` | источник исполнения или сверки не объявлен | остальные | то же | не снимается |
| `FILL_INVALID` | запись отнесена к варианту, но поле неверно | остальные | то же | не снимается |
| `OVERFILL` | подтверждено больше объёма входа | остаток `unknown`, `null` | не вызывается, в аргументах заглушка | не снимается |
| `STAGE1_FULL_CONTRACT` | в full несколько исполнений или одно не на весь объём | остаток точный, `confirmed` | не вызывается, заглушка | граница этапа 1 |
| `NO_MARK` (разность) | оба варианта известны, есть остаток, цены нет, она устарела или заблокирована поздним наблюдением | — | вызов с `mark: null` | новое наблюдение с ценой |

Причины `modeled` (`MISSING_DATA`, `CONFLICTING_DUPLICATE`, `TOUCH_UNCONFIRMED`, `ORDER_AMBIGUOUS`, `EQUAL_PRIORITY`, `STOP_PRICE_UNOBSERVED`, `PLAN_INVALID`) остались как в №1321.

Исключение `ReplayInputError` без результата остаётся для общего ввода: схема, режим, сторона, объём, вход, комиссия входа, отсечка, поток цен, пустой или повторяющийся `fill_sources`, запись без распознаваемого варианта, неверный `available_ts`.

Отказом не являются: точный повтор, любой порядок записей, равные моменты времени, сверка в момент исполнения.

## Схема входа и форма результата

Поля входа те же, что в №1321. Схема `enot-twins-replay/3`, потому что изменился смысл `seq` и сверок (поток вместо варианта).

```text
schema        "enot-twins-replay-result/3"
fill_mode, run_id, cutoff
fill_contract confirmed: stream "variant+source", sources "disjoint_additive", declared_sources[]
as_of         visible_events, last_seq, missing[], duplicates[], visible_fills, visible_checkpoints
mark          price | null, reason, source (seq, ts, available_ts, field), age,
              blocked_by_seq | null, used_by[]          — кто реально применил цену
stage1_calls  [{args {side, qty, entry, entry_fee, full[], partial[], mark},   — фактические аргументы
                reads[], placeholders[], difference}]
variants.<full|partial>
  fill_mode, outcome, reasons[], resolved[]
  executions[]  id, basis, fill_id, origin, seq, qty, price, fee, ts, available_ts, copies
  possible
  remaining     qty | null, status, complete_through | null,
                streams[]  source, fills, last_seq, required_count, checkpoints,
                           checkpoint {ts, count, available_ts, copies, evidence[]} | null
                ledger[]   id, basis, qty, remaining_after, known_at,
                           data {origin, fill_seq, ts, path, available_ts, evidence[], cross_source_tie}
  stage1_passed, stage1 | null, stage1_call | null,
  stage1_mark        — значение mark, фактически переданное в вызов
  stage1_mark_used   — этап 1 вернул estimate, то есть цена вошла в сумму
  stage1_scope       "all_executions" | "undisputed_only" | null
difference    status, partial_minus_full | null, reasons[], stage1_call | null, mark_used, fill_mode
```

**Соответствие полей отчёта этапу 1.** Общего `stage1_input` больше нет. Каждый вызов хранит полные аргументы в том виде, в каком они ушли в `compare`. `reads` перечисляет варианты, чей вывод этого вызова используется. `placeholders` перечисляет варианты, которые этапом 1 не выражаются: на их месте пустой список, вывод по ним не читается, у варианта `stage1_passed: false`. Пустой список без пометки означает «исполнений нет» и передаётся по-настоящему. Вывод по варианту, который вызов не читает, результатом не является: например, в вызове с ценой для известного варианта лежит и список неизвестного, и этап 1 посчитал бы ему число.

`stage1_scope: "undisputed_only"` означает, что `realized_gross`, `fees_paid` и `remaining_qty` в отчёте этапа 1 относятся только к бесспорным исполнениям, а не ко всему варианту.

Функция `reproduce(result)` по одному отчёту повторяет каждый вызов и проверяет: вывод равен показанному; показанные исполнения равны аргументу; `stage1_mark` равен аргументу `mark`; остаток этапа 1 равен `remaining.qty` и последней строке журнала; журнал совпадает с исполнениями; `stage1_mark_used`, `mark.used_by` и `difference.mark_used` следуют из статусов этапа 1; известный вариант посчитан с показанной ценой; заглушки пусты; неизвестный исход без суммы и цены. Пустой список означает совпадение.

## replay.py

```python
"""Воспроизведение двух альтернатив выхода (full и partial) на общей отсечке.

Два режима, которые нельзя смешать в одном сценарии (поле fill_mode):

confirmed
    Остаток меняют ТОЛЬКО переданные подтверждённые исполнения (fills): у
    каждого есть происхождение, вариант, собственный ID, номер в потоке
    варианта, объём, цена, комиссия, время и время доступности. Поток цен
    (events) в этом режиме даёт только цену переоценки и остаток не меняет.
    Поток исполнений — пара (вариант, источник): номера seq и сверки действуют
    внутри потока, потоки одного варианта складываются. Источники считаются
    непересекающимися: одно исполнение сообщает ровно один источник.

modeled
    Подтверждённых исполнений нет. Исполнения ВЫВОДЯТСЯ из потока цен по
    правилам заявок (plans). Каждое такое исполнение помечено
    basis="modeled_from_price", а его ID начинается с "modeled:".

Общее для обоих режимов
    На отсечке видны только записи с available_ts <= cutoff; у остальных
    читается одно поле available_ts. Порядок записей в списках не важен:
    порядок задают номера seq. Точный повтор записи учитывается один раз,
    повтор с другим содержимым не учитывается вовсе. Причина неизвестности
    одного варианта не отменяет определённый результат другого.

Арифметика и сравнения идут в собственном точном контексте Decimal: внешний
контекст не читается и не меняется, операторы +, -, * над Decimal не
используются.
"""
from decimal import (
    MAX_EMAX, MAX_PREC, MIN_EMIN, ROUND_HALF_EVEN,
    Context, Decimal, Inexact, InvalidOperation, Overflow, Rounded,
)
from itertools import permutations, product
import json
import re

__all__ = ["ReplayInputError", "replay", "reproduce",
           "SCHEMA", "RESULT_SCHEMA", "FILL_MODES"]

SCHEMA = "enot-twins-replay/3"
RESULT_SCHEMA = "enot-twins-replay-result/3"
VARIANTS = ("full", "partial")
FILL_MODES = ("confirmed", "modeled")
MAX_ORDERS = 8
MAX_TIE_ORDERINGS = 120

_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
_ZERO = Decimal(0)

_COMMON_KEYS = ("schema", "fill_mode", "run_id", "side", "qty", "entry",
                "entry_fee", "events")
_MODE_KEYS = {
    "modeled": ("fee_rates", "plans"),
    "confirmed": ("fill_sources", "fills", "fill_checkpoints"),
}
_ORDER_KEYS = ("order_id", "kind", "priority", "qty", "price")
_EVENT_KEYS = {
    "tick": ("seq", "ts", "available_ts", "type", "price"),
    "bar": ("seq", "ts", "available_ts", "type", "low", "high", "close"),
}
_FILL_KEYS = ("variant", "fill_id", "seq", "origin", "qty", "price", "fee",
              "ts", "available_ts")
_ORIGIN_KEYS = ("source", "record")
_CHECKPOINT_KEYS = ("variant", "source", "count", "ts", "available_ts")


class ReplayInputError(ValueError):
    """Ввод отклонён целиком. code — машинный код, path — место ошибки."""

    def __init__(self, code, path, message):
        super().__init__(f"{path}: {message} [{code}]")
        self.code = code
        self.path = path


def _exact_context():
    # Как в этапе 1: собственный контекст, любое округление — исключение.
    return Context(
        prec=MAX_PREC, rounding=ROUND_HALF_EVEN, Emin=MIN_EMIN, Emax=MAX_EMAX,
        capitals=1, clamp=0, flags=[],
        traps=[Inexact, Rounded, InvalidOperation, Overflow],
    )


def _text(number):
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _number(ctx, value, path, *, positive):
    if value is None:
        raise ReplayInputError("MISSING", path, "значение неизвестно")
    if type(value) is not str:
        raise ReplayInputError(
            "TYPE", path, f"нужна десятичная строка, получен {type(value).__name__}")
    if not _NUMBER.fullmatch(value):
        raise ReplayInputError(
            "FORMAT", path, "нужны цифры с необязательной дробной частью через точку")
    number = ctx.create_decimal(value)
    if positive and number == _ZERO:
        raise ReplayInputError("RANGE", path, "значение должно быть больше нуля")
    return number


def _integer(value, path, *, minimum):
    if type(value) is not int:
        raise ReplayInputError("TYPE", path, "нужно целое число")
    if value < minimum:
        raise ReplayInputError("RANGE", path, f"нужно целое не меньше {minimum}")
    return value


def _ident(value, path):
    if type(value) is not str:
        raise ReplayInputError("TYPE", path, "идентификатор должен быть строкой")
    if not _ID.fullmatch(value):
        raise ReplayInputError(
            "ID_FORMAT", path,
            "допустимы латиница, цифры, точка, дефис, подчёркивание; 1–64 знака")
    return value


def _mapping(raw, path, keys):
    if type(raw) is not dict:
        raise ReplayInputError("TYPE", path, "нужен dict")
    missing = [key for key in keys if key not in raw]
    if missing:
        raise ReplayInputError("MISSING", path, "нет полей: " + ", ".join(missing))
    if len(raw) != len(keys):
        raise ReplayInputError("FIELDS", path, "есть лишние поля")
    return raw


def _sequence(raw, path):
    if type(raw) not in (list, tuple):
        raise ReplayInputError("TYPE", path, "нужен список")
    return raw


def _visible(raw_list, name, cutoff):
    """Отбор по отсечке. У невидимых записей читается только available_ts."""
    visible = []
    for index, raw in enumerate(_sequence(raw_list, name)):
        path = f"{name}[{index}]"
        if type(raw) is not dict:
            raise ReplayInputError("TYPE", path, "нужен dict")
        if "available_ts" not in raw:
            raise ReplayInputError("MISSING", path, "нет поля available_ts")
        available = _integer(raw["available_ts"], path + ".available_ts", minimum=0)
        if available <= cutoff:
            visible.append((path, raw))
    return visible


# ---------------------------------------------------------------- поток цен

def _observation(ctx, raw, path):
    kind = raw.get("type")
    if type(kind) is not str or kind not in _EVENT_KEYS:
        raise ReplayInputError("EVENT_TYPE", path + ".type", "нужно 'tick' или 'bar'")
    _mapping(raw, path, _EVENT_KEYS[kind])
    obs = {
        "path": path,
        "seq": _integer(raw["seq"], path + ".seq", minimum=1),
        "ts": _integer(raw["ts"], path + ".ts", minimum=0),
        "available_ts": raw["available_ts"],
        "type": kind,
    }
    if obs["ts"] > obs["available_ts"]:
        raise ReplayInputError(
            "AVAILABILITY", path + ".available_ts",
            "событие не может стать известным раньше своего ts")
    fields = ("price",) if kind == "tick" else ("low", "high", "close")
    if any(raw[name] is None for name in fields):
        obs.update(priced=False, content=(obs["ts"], kind, None))
        return obs
    values = {name: _number(ctx, raw[name], f"{path}.{name}", positive=True)
              for name in fields}
    if kind == "tick":
        low = high = last = values["price"]
        field = "price"
    else:
        low, high, last = values["low"], values["high"], values["close"]
        field = "close"
        if low > high:
            raise ReplayInputError("BAR_RANGE", path, "low больше high")
        if not low <= last <= high:
            raise ReplayInputError(
                "BAR_RANGE", path + ".close", "close вне диапазона low..high")
    obs.update(priced=True, low=low, high=high, last=last, last_field=field,
               content=(obs["ts"], kind, low, high, last))
    return obs


def _price_stream(ctx, raw_events, cutoff):
    """Видимые наблюдения по возрастанию seq, повторы свёрнуты.

    Точный повтор (то же содержимое, другое время доставки) — одно наблюдение
    с самым ранним available_ts. Повтор с другим содержимым — номер занят, но
    цены нет (conflict=True): какая версия верна, неизвестно.
    """
    by_seq = {}
    for path, raw in _visible(raw_events, "events", cutoff):
        obs = _observation(ctx, raw, path)
        by_seq.setdefault(obs["seq"], []).append(obs)
    stream, duplicates = [], []
    for seq in sorted(by_seq):
        copies = by_seq[seq]
        identical = len({obs["content"] for obs in copies}) == 1
        obs = dict(copies[0])
        obs["available_ts"] = min(copy["available_ts"] for copy in copies)
        obs["conflict"] = not identical
        if not identical:
            obs["priced"] = False
        if len(copies) > 1:
            duplicates.append({"seq": seq, "copies": len(copies), "identical": identical})
        stream.append(obs)
    return stream, duplicates


# ------------------------------------------------- режим modeled: заявки

def _plan(ctx, raw, name, qty, sign):
    path = f"plans.{name}"
    orders, seen = [], set()
    if len(_sequence(raw, path)) > MAX_ORDERS:
        raise ReplayInputError("PLAN_SIZE", path, f"не больше {MAX_ORDERS} заявок на вариант")
    for index, item in enumerate(raw):
        here = f"{path}[{index}]"
        item = _mapping(item, here, _ORDER_KEYS)
        order_id = _ident(item["order_id"], here + ".order_id")
        if order_id in seen:
            raise ReplayInputError("ID_DUPLICATE", here + ".order_id", "ID уже был в этом варианте")
        seen.add(order_id)
        kind = item["kind"]
        if type(kind) is not str or kind not in ("target", "stop"):
            raise ReplayInputError("KIND", here + ".kind", "нужно 'target' или 'stop'")
        priority = _integer(item["priority"], here + ".priority", minimum=0)
        part = _number(ctx, item["qty"], here + ".qty", positive=True)
        if part > qty:
            raise ReplayInputError("OVERSELL", here + ".qty", "заявка больше объёма входа")
        if name == "full" and part != qty:
            raise ReplayInputError(
                "FULL_QTY", here + ".qty", "в full каждая заявка закрывает весь объём")
        price = _number(ctx, item["price"], here + ".price", positive=True)
        orders.append({"index": index, "id": order_id, "kind": kind,
                       "priority": priority, "qty": part, "price": price})
    # Каждая цель строго выгоднее каждого стопа; сравнение без умножения на знак.
    for target in orders:
        for stop in orders:
            if target["kind"] == "target" and stop["kind"] == "stop":
                better = (target["price"] > stop["price"] if sign == 1
                          else target["price"] < stop["price"])
                if not better:
                    raise ReplayInputError(
                        "PLAN_SIDES", path, "каждая цель должна быть выгоднее каждого стопа")
    return orders


def _interleavings(first, second):
    """Все слияния двух списков с сохранением порядка внутри каждого."""
    if not first or not second:
        yield tuple(first) + tuple(second)
        return
    for rest in _interleavings(first[1:], second):
        yield (first[0],) + rest
    for rest in _interleavings(first, second[1:]):
        yield (second[0],) + rest


def _key(fills):
    return frozenset((index, part, price) for index, part, price, _, _ in fills)


class _Modeled:
    """Все ещё возможные наборы модельных исполнений одного варианта."""

    def __init__(self, ctx, name, qty, sign, rates, orders=None, invalid=None):
        self.ctx, self.name, self.orders = ctx, name, orders or []
        self.qty, self.sign, self.rates = qty, sign, rates
        self.invalid = invalid
        # ключ (набор исполнений без номеров наблюдений) -> исполнения по порядку:
        # (index, qty, price, первое возможное seq, seq подтверждения)
        self.states = {frozenset(): ()}
        self.branches = []
        self.halt = None
        self.known_at = {}

    def _remaining(self, fills):
        rest = self.qty
        for _, part, _, _, _ in fills:
            rest = self.ctx.subtract(rest, part)
        return rest

    def closed(self):
        return all(self._remaining(fills) == _ZERO for fills in self.states.values())

    def stop_missing(self, reason):
        """Данных нет: открытый вариант дальше не ведётся."""
        if self.invalid is None and self.halt is None and not self.closed():
            self.halt = reason

    def _better(self, first, second):
        """first строго выгоднее second для стороны позиции."""
        return first > second if self.sign == 1 else first < second

    def _touched(self, fills, obs):
        favourable = obs["high"] if self.sign == 1 else obs["low"]
        adverse = obs["low"] if self.sign == 1 else obs["high"]
        done = {index for index, _, _, _, _ in fills}
        targets, stops = [], []
        for order in self.orders:
            if order["index"] in done:
                continue
            level = order["price"]
            if order["kind"] == "target":
                if self._better(favourable, level):
                    targets.append((order, "confirmed", level))
                elif favourable == level:
                    targets.append((order, "touch", level))
            elif not self._better(adverse, level):
                if not self._better(level, favourable):
                    price = level            # цена стопа была внутри наблюдения
                elif obs["low"] == obs["high"]:
                    price = obs["low"]       # одиночная цена за стопом: по ней
                else:
                    price = None             # бар целиком за стопом
                stops.append((order, "confirmed", price))
        return targets, stops

    def _orderings(self, items, nearest_is_highest, free):
        """Допустимые порядки заявок одной стороны внутри одного наблюдения.

        Ближняя к цене раньше дальней. При равной цене раньше меньший priority.
        При равных цене и priority порядок неизвестен: выдаются все перестановки.
        free=True: объёма хватает всем затронутым заявкам, порядок ничего не
        меняет, достаточно одного. Слишком большой перебор не выполняется:
        вместо списка порядков возвращается None.
        """
        ordered = sorted(items, key=lambda item: item[0]["priority"])
        ordered.sort(key=lambda item: item[0]["price"], reverse=nearest_is_highest)
        groups = []
        for item in ordered:
            tie = (item[0]["price"], item[0]["priority"])
            if groups and groups[-1][0] == tie:
                groups[-1][1].append(item)
            else:
                groups.append((tie, [item]))
        tied = [item[0]["id"] for _, group in groups if len(group) > 1 for item in group]
        if free:
            return [tuple(ordered)], tied
        count = 1
        for _, group in groups:
            for factor in range(2, len(group) + 1):
                count *= factor
        if count > MAX_TIE_ORDERINGS:
            return None, tied
        orders = [tuple(item for part in combo for item in part)
                  for combo in product(*(permutations(group) for _, group in groups))]
        return orders, tied

    def _apply(self, fills, rest, events, seq):
        if not events or rest == _ZERO:
            return [fills]
        (order, mode, price), tail = events[0], events[1:]
        out = []
        if mode == "touch":
            out += self._apply(fills, rest, tail, seq)      # касание без исполнения
        part = min(order["qty"], rest)
        filled = fills + ((order["index"], part, price, seq, seq),)
        out += self._apply(filled, self.ctx.subtract(rest, part), tail, seq)
        return out

    def step(self, obs, known_at):
        self.known_at[obs["seq"]] = known_at
        if self.invalid is not None or self.halt is not None or self.closed():
            return
        seq = obs["seq"]
        plans = []
        for fills in self.states.values():
            rest = self._remaining(fills)
            targets, stops = ([], []) if rest == _ZERO else self._touched(fills, obs)
            if any(price is None for _, _, price in stops):
                self.halt = {
                    "code": "STOP_PRICE_UNOBSERVED", "seq": seq,
                    "orders": [o["id"] for o, _, price in stops if price is None],
                    "text": "бар целиком за ценой стопа: цена исполнения не наблюдалась",
                }
                return
            plans.append((fills, rest, targets, stops))

        new_states = {}
        for fills, rest, targets, stops in plans:
            wanted = _ZERO
            for touched, _, _ in targets + stops:
                wanted = self.ctx.add(wanted, touched["qty"])
            free = wanted <= rest
            target_orders, tied_targets = self._orderings(targets, self.sign == -1, free)
            stop_orders, tied_stops = self._orderings(stops, self.sign == 1, free)
            if (target_orders is None or stop_orders is None
                    or len(target_orders) * len(stop_orders) > MAX_TIE_ORDERINGS):
                self.halt = {
                    "code": "EQUAL_PRIORITY", "seq": seq, "orders": tied_targets + tied_stops,
                    "text": "слишком много заявок с равной ценой и равным priority: "
                            "порядки не перебираются, вариант дальше не ведётся"}
                return
            per_tie = []
            for target_order in target_orders:
                for stop_order in stop_orders:
                    per_merge = []
                    for events in _interleavings(target_order, stop_order):
                        outs = self._apply(fills, rest, events, seq)
                        per_merge.append(frozenset(_key(f) for f in outs))
                        for result in outs:
                            self._merge(new_states, result)
                    if len(set(per_merge)) > 1:
                        self._branch(
                            "ORDER_AMBIGUOUS", seq, [o["id"] for o, _, _ in targets + stops],
                            "цель и стоп затронуты одним наблюдением, порядок внутри него неизвестен")
                    if any(len(keys) > 1 for keys in per_merge):
                        self._branch(
                            "TOUCH_UNCONFIRMED", seq,
                            [o["id"] for o, mode, _ in targets if mode == "touch"],
                            "цена коснулась цели без прохода: исполнение не подтверждено")
                    per_tie.append(frozenset().union(*per_merge))
            if len(set(per_tie)) > 1:
                self._branch(
                    "EQUAL_PRIORITY", seq, tied_targets + tied_stops,
                    "заявки с равной ценой и равным priority: их порядок меняет объём или ID исполнения")
        self.states = new_states

    def _branch(self, code, seq, orders, text):
        record = {"code": code, "seq": seq, "orders": orders, "text": text}
        if record not in self.branches:
            self.branches.append(record)

    @staticmethod
    def _merge(states, fills):
        key = _key(fills)
        known = states.get(key)
        if known is None:
            states[key] = fills
            return
        spans = {index: (low, high) for index, _, _, low, high in fills}
        states[key] = tuple(
            (index, part, price, min(low, spans[index][0]), max(high, spans[index][1]))
            for index, part, price, low, high in known)

    def _execution(self, run_id, fill):
        index, part, price, first_seq, confirmed_seq = fill
        order = self.orders[index]
        fee = self.ctx.multiply(self.ctx.multiply(part, price), self.rates[order["kind"]])
        return {
            "id": f"modeled:{run_id}:{self.name}:{order['id']}",
            "basis": "modeled_from_price",
            "order_id": order["id"], "kind": order["kind"],
            "qty": _text(part), "price": _text(price), "fee": _text(fee),
            "first_seq": first_seq, "confirmed_seq": confirmed_seq,
            "known_at": self.known_at[confirmed_seq],
        }

    def summary(self, run_id):
        if self.invalid is not None:
            return {
                "fill_mode": "modeled", "outcome": "unknown", "reasons": [self.invalid],
                "resolved": [], "executions": [], "possible": None,
                "remaining": {"qty": None, "status": "unknown", "complete_through": None,
                              "streams": None, "ledger": []},
                "_list": None,
            }
        states = list(self.states.values())
        common = frozenset.intersection(*self.states.keys())
        spans = {}
        for fills in states:
            for index, _, _, low, high in fills:
                old = spans.get(index, (low, high))
                spans[index] = (min(low, old[0]), max(high, old[1]))
        certain = [(index, part, price) + spans[index]
                   for index, part, price, _, _ in states[0] if (index, part, price) in common]
        executions = [self._execution(run_id, fill) for fill in certain]
        ambiguous = len(states) > 1
        known = not ambiguous and self.halt is None
        reasons = (list(self.branches) if ambiguous else []) + ([self.halt] if self.halt else [])
        possible = None
        if ambiguous:
            possible = [
                [{k: e[k] for k in ("id", "qty", "price", "fee")}
                 for e in (self._execution(run_id, fill) for fill in fills)]
                for fills in states]
        rest, ledger = self.qty, []
        for fill, execution in zip(certain, executions):
            rest = self.ctx.subtract(rest, fill[1])
            ledger.append({
                "id": execution["id"], "basis": "modeled_from_price",
                "data": {"events_seq": [execution["first_seq"], execution["confirmed_seq"]],
                         "known_at": execution["known_at"]},
                "qty": execution["qty"], "remaining_after": _text(rest),
                "known_at": max([execution["known_at"]] + [l["known_at"] for l in ledger])})
        return {
            "fill_mode": "modeled",
            "outcome": "known" if known else "unknown",
            "reasons": reasons,
            "resolved": [] if ambiguous else list(self.branches),
            "executions": executions,
            "possible": possible,
            "remaining": {"qty": _text(rest), "status": "modeled" if known else "upper_bound",
                          "complete_through": None, "streams": None, "ledger": ledger},
            "_list": ([{k: e[k] for k in ("id", "qty", "price", "fee")} for e in executions]
                      if known or rest != _ZERO else None),
        }


# ------------------------------------- режим confirmed: переданные исполнения

_REASON_ORDER = ("FILL_INVALID", "ORIGIN_UNDECLARED", "FILL_CONFLICT", "FILL_ORDER",
                 "CHECKPOINT_CONFLICT", "FILL_GAP", "COMPLETENESS_STALE", "OVERFILL",
                 "STAGE1_FULL_CONTRACT")


def _variant_of(raw, path):
    name = raw.get("variant")
    if type(name) is not str or name not in VARIANTS:
        raise ReplayInputError(
            "VARIANT", path + ".variant", "нужно 'full' или 'partial': запись нельзя отнести к варианту")
    return name


def _fill(ctx, raw, path, index):
    _mapping(raw, path, _FILL_KEYS)
    origin = _mapping(raw["origin"], path + ".origin", _ORIGIN_KEYS)
    rec = {
        "path": path, "index": index, "variant": raw["variant"],
        "fill_id": _ident(raw["fill_id"], path + ".fill_id"),
        "seq": _integer(raw["seq"], path + ".seq", minimum=1),
        "source": _ident(origin["source"], path + ".origin.source"),
        "record": _ident(origin["record"], path + ".origin.record"),
        "qty": _number(ctx, raw["qty"], path + ".qty", positive=True),
        "price": _number(ctx, raw["price"], path + ".price", positive=True),
        "fee": _number(ctx, raw["fee"], path + ".fee", positive=False),
        "ts": _integer(raw["ts"], path + ".ts", minimum=0),
        "available_ts": raw["available_ts"],
    }
    if rec["ts"] > rec["available_ts"]:
        raise ReplayInputError(
            "AVAILABILITY", path + ".available_ts",
            "отчёт не может стать известным раньше исполнения")
    rec["content"] = tuple(rec[k] for k in
                           ("variant", "seq", "source", "record", "qty", "price", "fee", "ts"))
    return rec


def _checkpoint(raw, path, index):
    _mapping(raw, path, _CHECKPOINT_KEYS)
    point = {
        "path": path, "index": index, "variant": raw["variant"],
        "source": _ident(raw["source"], path + ".source"),
        "count": _integer(raw["count"], path + ".count", minimum=0),
        "ts": _integer(raw["ts"], path + ".ts", minimum=0),
        "available_ts": raw["available_ts"],
    }
    if point["ts"] > point["available_ts"]:
        raise ReplayInputError(
            "AVAILABILITY", path + ".available_ts",
            "сверка не может стать известной раньше своего ts")
    return point


def _evidence(copies):
    """Копии одной записи: первой идёт та, что стала доступна раньше всех.

    При равном времени доступности первой считается запись с меньшим номером
    в списке входа. Каждая строка указывает путь и время доступности ИМЕННО
    этой копии, поэтому путь и время в свидетельстве всегда от одной записи.
    """
    ordered = sorted(copies, key=lambda rec: (rec["available_ts"], rec["index"]))
    return [{"path": rec["path"], "available_ts": rec["available_ts"]} for rec in ordered]


def _reason_key(reason):
    # Сначала содержание без позиционных ссылок на вход, затем сами ссылки:
    # порядок причин не зависит от порядка записей во входе.
    body = {key: value for key, value in reason.items() if key not in ("path", "paths")}
    return (_REASON_ORDER.index(reason["code"]),
            json.dumps(body, sort_keys=True, ensure_ascii=True),
            json.dumps(reason, sort_keys=True, ensure_ascii=True))


def _confirmed(ctx, scenario, cutoff, qty, max_checkpoint_age):
    sources = [_ident(item, f"fill_sources[{index}]") for index, item in
               enumerate(_sequence(scenario["fill_sources"], "fill_sources"))]
    if not sources:
        raise ReplayInputError("SOURCES", "fill_sources", "нужен хотя бы один объявленный источник")
    if len(set(sources)) != len(sources):
        raise ReplayInputError("SOURCES", "fill_sources", "источник объявлен дважды")
    reasons = {name: [] for name in VARIANTS}
    # Поток — пара (вариант, источник). Номера seq и сверки действуют внутри потока.
    seen = {name: {source: set() for source in sources} for name in VARIANTS}
    parsed, counts = [], {"fills": 0, "checkpoints": 0}

    for index, (path, raw) in enumerate(_visible(scenario["fills"], "fills", cutoff)):
        name = _variant_of(raw, path)
        counts["fills"] += 1
        try:
            rec = _fill(ctx, raw, path, index)
        except ReplayInputError as error:
            reasons[name].append({
                "code": "FILL_INVALID", "path": error.path, "error": error.code,
                "text": "запись отклонена и не учтена"})
            continue
        if rec["source"] not in sources:
            reasons[name].append({
                "code": "ORIGIN_UNDECLARED", "path": path, "fill_id": rec["fill_id"],
                "source": rec["source"],
                "text": "источник не объявлен в fill_sources: исполнение не учтено"})
            continue
        seen[name][rec["source"]].add(rec["seq"])
        parsed.append(rec)

    # 1. Один fill_id — одно содержимое (вариант, источник, запись, номер, числа, ts).
    groups = {}
    for rec in parsed:
        groups.setdefault(rec["fill_id"], []).append(rec)
    single = []
    for fill_id, copies in groups.items():
        if len({rec["content"] for rec in copies}) > 1:
            for name in VARIANTS:
                if any(rec["variant"] == name for rec in copies):
                    reasons[name].append({
                        "code": "FILL_CONFLICT", "fill_id": fill_id,
                        "paths": [e["path"] for e in _evidence(copies)],
                        "text": "один ID пришёл с разным содержимым: ни одна версия не учтена"})
            continue
        evidence = _evidence(copies)
        single.append(dict(copies[0], copies=len(copies), evidence=evidence,
                           path=evidence[0]["path"],
                           available_ts=evidence[0]["available_ts"]))

    # 2. Одна запись источника (source, record) — один fill_id.
    by_record = {}
    for rec in single:
        by_record.setdefault((rec["source"], rec["record"]), []).append(rec)
    unique = []
    for (source, record), same in by_record.items():
        if len(same) > 1:
            for name in VARIANTS:
                if any(rec["variant"] == name for rec in same):
                    reasons[name].append({
                        "code": "FILL_CONFLICT", "source": source, "record": record,
                        "fill_ids": sorted(rec["fill_id"] for rec in same),
                        "text": "одна запись источника под разными ID: ни один не учтён"})
            continue
        unique.append(same[0])

    # 3. Один номер потока — один fill_id.
    accepted = {name: {source: {} for source in sources} for name in VARIANTS}
    for rec in unique:
        accepted[rec["variant"]][rec["source"]].setdefault(rec["seq"], []).append(rec)

    points = {name: {source: {} for source in sources} for name in VARIANTS}
    for index, (path, raw) in enumerate(
            _visible(scenario["fill_checkpoints"], "fill_checkpoints", cutoff)):
        name = _variant_of(raw, path)
        counts["checkpoints"] += 1
        try:
            point = _checkpoint(raw, path, index)
        except ReplayInputError as error:
            reasons[name].append({
                "code": "FILL_INVALID", "path": error.path, "error": error.code,
                "text": "запись отклонена и не учтена"})
            continue
        if point["source"] not in sources:
            reasons[name].append({
                "code": "ORIGIN_UNDECLARED", "path": path, "source": point["source"],
                "text": "источник не объявлен в fill_sources: сверка не учтена"})
            continue
        # Точный повтор сверки (тот же момент и счётчик) — одна сверка.
        points[name][point["source"]].setdefault(
            (point["ts"], point["count"]), []).append(point)

    reports = {}
    for name in VARIANTS:
        why = reasons[name]
        kept_all, streams, stale = [], [], []
        for source in sources:
            kept = []
            for seq in sorted(accepted[name][source]):
                same = accepted[name][source][seq]
                if len(same) > 1:
                    why.append({
                        "code": "FILL_CONFLICT", "source": source, "seq": seq,
                        "fill_ids": sorted(rec["fill_id"] for rec in same),
                        "text": "один номер seq потока у разных ID: ни одно из них не учтено"})
                else:
                    kept.append(same[0])
            # Отчёты потока нумеруются в порядке исполнения: ts не убывает с seq.
            for before, after in zip(kept, kept[1:]):
                if after["ts"] < before["ts"]:
                    why.append({
                        "code": "FILL_ORDER", "source": source,
                        "fill_ids": [before["fill_id"], after["fill_id"]],
                        "text": "время исполнения убывает с ростом номера потока: "
                                "порядок и полнота потока неизвестны"})

            history = []
            for (ts, count), copies in sorted(points[name][source].items()):
                evidence = _evidence(copies)
                history.append({"ts": ts, "count": count, "copies": len(copies),
                                "evidence": evidence,
                                "available_ts": evidence[0]["available_ts"]})
            conflict = None
            # Вся история, а не только последняя сверка.
            for before, after in zip(history, history[1:]):
                if before["ts"] < after["ts"] and after["count"] < before["count"]:
                    conflict = {
                        "code": "CHECKPOINT_CONFLICT", "source": source,
                        "checkpoints": [[before["ts"], before["count"]],
                                        [after["ts"], after["count"]]],
                        "text": "счётчик сверок убывает со временем: полнота потока неизвестна"}
                    break
            if conflict is None:
                for point in history:
                    for rec in kept:
                        inside = rec["seq"] <= point["count"]
                        if (inside and rec["ts"] > point["ts"]) or (
                                not inside and rec["ts"] < point["ts"]):
                            conflict = {
                                "code": "CHECKPOINT_CONFLICT", "source": source,
                                "fill_id": rec["fill_id"],
                                "checkpoints": [[point["ts"], point["count"]]],
                                "text": "время исполнения противоречит сверке: "
                                        "полнота потока неизвестна"}
                            break
                    if conflict is not None:
                        break
            if conflict is not None:
                why.append(conflict)
            usable = history if conflict is None else []
            # Последняя по времени сверка; при равном времени — с большим счётчиком.
            latest = usable[-1] if usable else None
            required = max((point["count"] for point in usable), default=0)

            numbers = sorted(seen[name][source])
            top = max(numbers[-1] if numbers else 0, required)
            gaps, previous = [], 0
            for number in numbers + [top + 1]:
                if number > previous + 1:
                    gaps.append([previous + 1, number - 1])
                previous = number
            if gaps:
                why.append({
                    "code": "FILL_GAP", "source": source, "missing_seq": gaps,
                    "text": "отчёты потока с этими номерами недоступны на отсечке"})
            if max_checkpoint_age is not None and (
                    latest is None or cutoff - latest["ts"] > max_checkpoint_age):
                stale.append({"source": source,
                              "age": None if latest is None else cutoff - latest["ts"]})
            streams.append({
                "source": source, "fills": len(kept), "last_seq": numbers[-1] if numbers else None,
                "required_count": required,
                "checkpoints": len(history),
                "checkpoint": None if latest is None else {
                    "ts": latest["ts"], "count": latest["count"],
                    "available_ts": latest["available_ts"], "copies": latest["copies"],
                    "evidence": latest["evidence"]},
            })
            kept_all.extend(kept)
        if stale:
            why.append({
                "code": "COMPLETENESS_STALE", "sources": stale,
                "text": "нет достаточно свежей сверки полноты у объявленного источника"})

        # Общий порядок варианта: время исполнения, затем источник и номер потока.
        kept_all.sort(key=lambda rec: (rec["ts"], rec["source"], rec["seq"]))
        total = _ZERO
        for rec in kept_all:
            total = ctx.add(total, rec["qty"])
        overfill = total > qty
        if overfill:
            why.append({
                "code": "OVERFILL", "confirmed_qty": _text(total),
                "text": "подтверждено больше объёма входа: остаток не определён"})
        elif name == "full" and kept_all and not (len(kept_all) == 1 and total == qty):
            why.append({
                "code": "STAGE1_FULL_CONTRACT",
                "text": "этап 1 принимает в full только одно исполнение на весь объём"})
        why.sort(key=_reason_key)

        executions, ledger, rest, known_at = [], [], qty, 0
        for rec in kept_all:
            rest = ctx.subtract(rest, rec["qty"])
            known_at = max(known_at, rec["available_ts"])
            ident = "confirmed:" + rec["fill_id"]
            origin = {"source": rec["source"], "record": rec["record"]}
            tie = any(other["ts"] == rec["ts"] and other["source"] != rec["source"]
                      for other in kept_all)
            executions.append({
                "id": ident, "basis": "confirmed_report", "fill_id": rec["fill_id"],
                "origin": origin, "seq": rec["seq"],
                "qty": _text(rec["qty"]), "price": _text(rec["price"]), "fee": _text(rec["fee"]),
                "ts": rec["ts"], "available_ts": rec["available_ts"], "copies": rec["copies"]})
            ledger.append({
                "id": ident, "basis": "confirmed_report",
                "data": {"origin": origin, "fill_seq": rec["seq"], "ts": rec["ts"],
                         "path": rec["path"], "available_ts": rec["available_ts"],
                         "evidence": rec["evidence"], "cross_source_tie": tie},
                "qty": _text(rec["qty"]),
                "remaining_after": None if overfill else _text(rest),
                "known_at": known_at})
        known = not why
        if overfill:
            status = "unknown"
        elif all(reason["code"] == "STAGE1_FULL_CONTRACT" for reason in why):
            status = "confirmed"
        else:
            status = "upper_bound"
        blocked = overfill or any(r["code"] == "STAGE1_FULL_CONTRACT" for r in why)
        passable = not blocked and (known or total < qty)
        covered = [s["checkpoint"]["ts"] for s in streams if s["checkpoint"] is not None]
        reports[name] = {
            "fill_mode": "confirmed",
            "outcome": "known" if known else "unknown",
            "reasons": why,
            "resolved": [],
            "executions": executions,
            "possible": None,
            "remaining": {
                "qty": None if overfill else _text(rest), "status": status,
                "complete_through": min(covered) if len(covered) == len(streams) else None,
                "streams": streams,
                "ledger": ledger},
            "_list": ([{k: e[k] for k in ("id", "qty", "price", "fee")} for e in executions]
                      if passable else None),
        }
    return reports, counts


# ------------------------------------------------------------------ этап 1

def _load_compare(compare):
    if compare is not None:
        return compare
    try:
        from .exit_compare import compare as found
    except ImportError:
        from exit_compare import compare as found
    return found


def reproduce(result, compare=None):
    """Повторить этап 1 по одному только отчёту. Возвращает список расхождений.

    Каждый элемент result["stage1_calls"] хранит ПОЛНЫЕ фактические аргументы
    вызова (args). Проверяется, что повтор вызова даёт те же отчёты вариантов
    и ту же разность, что показанные исполнения, остаток, цена переоценки и
    признак её применения совпадают с аргументами и выводами этапа 1, а
    неизвестные исходы остались без суммы и без цены.
    """
    stage1 = _load_compare(compare)
    problems = []
    used = set()
    calls = result["stage1_calls"]
    shown_mark = result["mark"]["price"]
    for number, call in enumerate(calls):
        args = call["args"]
        if any(args[key] != calls[0]["args"][key] for key in args if key != "mark"):
            problems.append(f"вызов {number}: аргументы кроме mark отличаются от вызова 0")
        if set(call["reads"]) & set(call["placeholders"]):
            problems.append(f"вызов {number}: вариант и читается, и заглушка")
        if not call["reads"]:
            problems.append(f"вызов {number}: ни один вывод не используется")
        try:
            out = stage1(**args)
        except Exception as error:      # отчёт испорчен так, что этап 1 его отклоняет
            problems.append(f"вызов {number}: этап 1 отклонил аргументы ({type(error).__name__})")
            used.update(call["reads"])
            continue
        for name in call["reads"]:
            used.add(name)
            report = result["variants"][name]
            if report["stage1_call"] != number or out[name] != report["stage1"]:
                problems.append(f"{name}: отчёт этапа 1 не совпал с вызовом {number}")
            if report["stage1_mark"] != args["mark"]:
                problems.append(f"{name}: показанная цена не равна аргументу mark вызова {number}")
            shown = [{k: e[k] for k in ("id", "qty", "price", "fee")}
                     for e in report["executions"]]
            if args[name] != shown:
                problems.append(f"{name}: показанные исполнения не равны аргументу вызова {number}")
        for name in call["placeholders"]:
            if args[name] != [] or result["variants"][name]["stage1_passed"]:
                problems.append(f"{name}: заглушка в вызове {number} не пуста или вариант передан")
        if call["difference"]:
            mine = result["difference"]
            theirs = out["difference"]
            if (mine["stage1_call"], mine["status"], mine["partial_minus_full"]) != (
                    number, theirs["status"], theirs["partial_minus_full"]):
                problems.append(f"difference: не совпала с вызовом {number}")
            if sorted(call["reads"]) != sorted(VARIANTS):
                problems.append(f"difference: вызов {number} читает не оба варианта")
    unknown, estimated = False, []
    for name in VARIANTS:
        report = result["variants"][name]
        passed = report["stage1"] is not None
        if passed != (name in used) or passed != report["stage1_passed"]:
            problems.append(f"{name}: отчёт этапа 1 без вызова или вызов без отчёта")
        ledger = report["remaining"]["ledger"]
        if [line["id"] for line in ledger] != [e["id"] for e in report["executions"]]:
            problems.append(f"{name}: журнал остатка не совпал с исполнениями")
        if ledger and ledger[-1]["remaining_after"] != report["remaining"]["qty"]:
            problems.append(f"{name}: последняя строка журнала не равна остатку")
        if passed:
            if report["stage1"]["remaining_qty"] != report["remaining"]["qty"]:
                problems.append(f"{name}: остаток этапа 1 не равен показанному остатку")
            applied = report["stage1"]["status"] == "estimate"
            if report["stage1_mark_used"] != applied:
                problems.append(f"{name}: признак применения цены не совпал с выводом этапа 1")
            if applied:
                estimated.append(name)
            scope = "all_executions" if report["outcome"] == "known" else "undisputed_only"
            if report["stage1_scope"] != scope:
                problems.append(f"{name}: область отчёта этапа 1 указана неверно")
            if report["outcome"] == "known" and report["stage1_mark"] != shown_mark:
                problems.append(f"{name}: известный вариант посчитан не с показанной ценой")
        elif report["stage1_mark_used"] or report["stage1_scope"] is not None \
                or report["stage1_mark"] is not None or report["stage1_call"] is not None:
            problems.append(f"{name}: поля этапа 1 заполнены без вызова")
        if report["outcome"] == "unknown":
            unknown = True
            if not report["reasons"]:
                problems.append(f"{name}: неизвестный исход без причины")
            if report["stage1_mark"] is not None:
                problems.append(f"{name}: неизвестный исход получил цену переоценки")
            if passed and (report["stage1"]["status"] != "unknown"
                           or report["stage1"]["total_net"] is not None):
                problems.append(f"{name}: неизвестный исход получил сумму")
        elif report["reasons"]:
            problems.append(f"{name}: известный исход с причиной отказа")
    if result["mark"]["used_by"] != estimated:
        problems.append("mark: список вариантов, применивших цену, неверен")
    mine = result["difference"]
    if unknown and (mine["status"] != "unknown" or mine["partial_minus_full"] is not None
                    or mine["stage1_call"] is not None):
        problems.append("difference: число при неизвестном варианте")
    if not unknown and not any(call["difference"] for call in calls):
        problems.append("difference: нет вызова этапа 1")
    if mine["mark_used"] != (mine["status"] == "estimate"):
        problems.append("difference: признак применения цены неверен")
    return problems


# ------------------------------------------------------------------- вход

def replay(scenario, cutoff, *, max_mark_age=None, max_checkpoint_age=None, compare=None):
    """Воспроизвести сценарий на отсечке cutoff. Возвращает новый dict.

    scenario — dict схемы SCHEMA с обязательным fill_mode; вход не изменяется.
    max_mark_age — предел возраста цены переоценки (cutoff - ts).
    max_checkpoint_age — только для confirmed: предел возраста сверки полноты
    у КАЖДОГО объявленного источника.
    compare — функция этапа 1; по умолчанию exit_compare.compare.
    Неверный общий ввод: ReplayInputError. Ошибка внутри одного варианта
    (план, запись исполнения) делает неизвестным только этот вариант.
    """
    cutoff = _integer(cutoff, "cutoff", minimum=0)
    if max_mark_age is not None:
        max_mark_age = _integer(max_mark_age, "max_mark_age", minimum=0)
    if max_checkpoint_age is not None:
        max_checkpoint_age = _integer(max_checkpoint_age, "max_checkpoint_age", minimum=0)
    if type(scenario) is not dict:
        raise ReplayInputError("TYPE", "scenario", "нужен dict")
    if scenario.get("schema") != SCHEMA:
        raise ReplayInputError("SCHEMA", "schema", f"нужно {SCHEMA!r}")
    mode = scenario.get("fill_mode")
    if type(mode) is not str or mode not in FILL_MODES:
        raise ReplayInputError(
            "FILL_MODE", "fill_mode", "нужно явно указать 'confirmed' или 'modeled'")
    other = FILL_MODES[1 - FILL_MODES.index(mode)]
    foreign = [key for key in _MODE_KEYS[other] if key in scenario]
    if foreign:
        raise ReplayInputError(
            "MODE_FIELDS", "scenario",
            f"поля режима {other} недопустимы при fill_mode={mode}: " + ", ".join(foreign))
    if mode == "modeled" and max_checkpoint_age is not None:
        raise ReplayInputError(
            "MODE_FIELDS", "max_checkpoint_age", "сверка полноты есть только в режиме confirmed")
    _mapping(scenario, "scenario", _COMMON_KEYS + _MODE_KEYS[mode])
    run_id = _ident(scenario["run_id"], "run_id")
    side = scenario["side"]
    if type(side) is not str or side not in ("long", "short"):
        raise ReplayInputError("SIDE", "side", "нужно 'long' или 'short'")
    sign = 1 if side == "long" else -1

    ctx = _exact_context()
    qty = _number(ctx, scenario["qty"], "qty", positive=True)
    _number(ctx, scenario["entry"], "entry", positive=True)
    _number(ctx, scenario["entry_fee"], "entry_fee", positive=False)

    models = {}
    if mode == "modeled":
        raw_rates = _mapping(scenario["fee_rates"], "fee_rates", ("target", "stop"))
        rates = {kind: _number(ctx, raw_rates[kind], f"fee_rates.{kind}", positive=False)
                 for kind in ("target", "stop")}
        raw_plans = _mapping(scenario["plans"], "plans", VARIANTS)
        for name in VARIANTS:
            try:
                orders = _plan(ctx, raw_plans[name], name, qty, sign)
                models[name] = _Modeled(ctx, name, qty, sign, rates, orders=orders)
            except ReplayInputError as error:
                models[name] = _Modeled(ctx, name, qty, sign, rates, invalid={
                    "code": "PLAN_INVALID", "path": error.path, "error": error.code,
                    "text": "план варианта отклонён: вариант не воспроизводится"})

    stream, duplicates = _price_stream(ctx, scenario["events"], cutoff)
    expected, last_ts, mark_obs, missing, known_at = 1, None, None, [], 0
    blocked_by = None       # номер более позднего наблюдения без пригодной цены

    def lose(gap):
        missing.append(gap)
        for model in models.values():
            model.stop_missing(gap)

    for obs in stream:
        known_at = max(known_at, obs["available_ts"])
        if obs["seq"] > expected:
            lose({"code": "MISSING_DATA", "from_seq": expected, "to_seq": obs["seq"] - 1,
                  "text": "наблюдения с этими номерами недоступны на отсечке"})
        expected = obs["seq"] + 1
        if obs["conflict"]:
            lose({"code": "CONFLICTING_DUPLICATE", "from_seq": obs["seq"], "to_seq": obs["seq"],
                  "text": "один номер наблюдения пришёл с разным содержимым"})
            blocked_by = obs["seq"]
            continue
        if last_ts is not None and obs["ts"] < last_ts:
            raise ReplayInputError("TS_ORDER", obs["path"] + ".ts", "ts не может убывать с ростом seq")
        last_ts = obs["ts"]
        if not obs["priced"]:
            lose({"code": "MISSING_DATA", "from_seq": obs["seq"], "to_seq": obs["seq"],
                  "text": "наблюдение без цены"})
            blocked_by = obs["seq"]
            continue
        mark_obs, blocked_by = obs, None
        for model in models.values():
            model.step(obs, known_at)

    if mark_obs is None:
        mark = {"price": None, "reason": "NO_OBSERVATION", "source": None, "age": None,
                "blocked_by_seq": blocked_by}
    else:
        age = cutoff - mark_obs["ts"]
        stale = max_mark_age is not None and age > max_mark_age
        # Позже последней цены есть видимое наблюдение без пригодной цены:
        # известно, что цена менялась, но какая она — нет. Старая не применяется.
        reason = "LATER_OBSERVATION_UNUSABLE" if blocked_by is not None else (
            "STALE" if stale else None)
        mark = {
            "price": None if reason else _text(mark_obs["last"]),
            "reason": reason,
            "source": {"seq": mark_obs["seq"], "ts": mark_obs["ts"],
                       "available_ts": mark_obs["available_ts"], "field": mark_obs["last_field"]},
            "age": age,
            "blocked_by_seq": blocked_by,
        }

    if mode == "modeled":
        reports = {name: models[name].summary(run_id) for name in VARIANTS}
        counts = {"fills": None, "checkpoints": None}
    else:
        reports, counts = _confirmed(ctx, scenario, cutoff, qty, max_checkpoint_age)

    lists = {name: reports[name].pop("_list") for name in VARIANTS}
    placeholders = [name for name in VARIANTS if lists[name] is None]

    def arguments(wanted):
        # Ровно то, что уходит в этап 1; новая копия на каждый вызов.
        return {"side": side, "qty": scenario["qty"], "entry": scenario["entry"],
                "entry_fee": scenario["entry_fee"],
                "full": [dict(item) for item in lists["full"] or []],
                "partial": [dict(item) for item in lists["partial"] or []],
                "mark": wanted}

    stage1 = _load_compare(compare)
    calls, outputs = [], []
    for name in VARIANTS:
        report = reports[name]
        known = report["outcome"] == "known"
        report["stage1_passed"] = lists[name] is not None
        report["stage1"], report["stage1_mark"], report["stage1_call"] = None, None, None
        report["stage1_mark_used"], report["stage1_scope"] = False, None
        if lists[name] is None:
            continue
        wanted = mark["price"] if known else None
        for number, call in enumerate(calls):
            if call["args"]["mark"] == wanted:
                break
        else:
            number = len(calls)
            args = arguments(wanted)
            calls.append({"args": args, "reads": [], "placeholders": list(placeholders),
                          "difference": False})
            outputs.append(stage1(**arguments(wanted)))
        calls[number]["reads"].append(name)
        report["stage1"] = outputs[number][name]
        report["stage1_mark"] = wanted
        report["stage1_call"] = number
        report["stage1_mark_used"] = report["stage1"]["status"] == "estimate"
        report["stage1_scope"] = "all_executions" if known else "undisputed_only"
        if not known and report["stage1"]["status"] != "unknown":
            raise AssertionError("неизвестный исход получил числовую оценку")
        if report["stage1"]["remaining_qty"] != report["remaining"]["qty"]:
            raise AssertionError("остаток этапа 1 разошёлся с журналом остатка")

    if all(reports[name]["outcome"] == "known" for name in VARIANTS):
        number = reports["full"]["stage1_call"]
        calls[number]["difference"] = True
        difference = dict(outputs[number]["difference"], reasons=[], stage1_call=number)
        if difference["status"] == "unknown":
            difference["reasons"].append({
                "code": "NO_MARK", "detail": mark["reason"],
                "text": "есть открытый остаток, а цены переоценки на отсечке нет"})
    else:
        difference = {
            "status": "unknown", "partial_minus_full": None,
            "reasons": [dict(reason, variant=name) for name in VARIANTS
                        if reports[name]["outcome"] == "unknown"
                        for reason in reports[name]["reasons"]],
            "stage1_call": None,
        }
    difference["mark_used"] = difference["status"] == "estimate"
    difference["fill_mode"] = mode
    mark["used_by"] = [name for name in VARIANTS if reports[name]["stage1_mark_used"]]
    return {
        "schema": RESULT_SCHEMA,
        "fill_mode": mode,
        "run_id": run_id,
        "cutoff": cutoff,
        "fill_contract": None if mode == "modeled" else {
            "stream": "variant+source", "sources": "disjoint_additive",
            "declared_sources": list(scenario["fill_sources"])},
        "as_of": {"visible_events": len(stream), "last_seq": expected - 1 if stream else None,
                  "missing": missing, "duplicates": duplicates,
                  "visible_fills": counts["fills"],
                  "visible_checkpoints": counts["checkpoints"]},
        "mark": mark,
        "stage1_calls": calls,
        "variants": reports,
        "difference": difference,
    }
```

## test_replay.py

```python
import copy
import decimal
import json
import random
import unittest
from fractions import Fraction

from exit_compare import compare
from replay import FILL_MODES, RESULT_SCHEMA, SCHEMA, ReplayInputError, replay, reproduce

SOURCE = "synthetic-ledger"


def tick(seq, price, available=None):
    return {"seq": seq, "ts": seq * 10,
            "available_ts": seq * 10 if available is None else available,
            "type": "tick", "price": price}


def bar(seq, low, high, close, available=None):
    return {"seq": seq, "ts": seq * 10,
            "available_ts": seq * 10 if available is None else available,
            "type": "bar", "low": low, "high": high, "close": close}


def order(order_id, kind, qty, price, priority=0):
    return {"order_id": order_id, "kind": kind, "priority": priority, "qty": qty, "price": price}


def modeled(events, side="long", full=None, partial=None):
    up = side == "long"
    return {
        "schema": SCHEMA, "fill_mode": "modeled", "run_id": "syn-" + side, "side": side,
        "qty": "2", "entry": "100", "entry_fee": "0.1",
        "fee_rates": {"target": "0.0002", "stop": "0.0005"},
        "plans": {
            "full": full if full is not None else [
                order("FT", "target", "2", "120" if up else "80"),
                order("FS", "stop", "2", "90" if up else "110")],
            "partial": partial if partial is not None else [
                order("PT1", "target", "1", "110" if up else "90"),
                order("PT2", "target", "1", "120" if up else "80"),
                order("PS", "stop", "2", "90" if up else "110")],
        },
        "events": events,
    }


def fill(variant, fill_id, seq, qty, price, fee, ts, available=None, source=SOURCE):
    return {"variant": variant, "fill_id": fill_id, "seq": seq,
            "origin": {"source": source, "record": "row-" + fill_id},
            "qty": qty, "price": price, "fee": fee, "ts": ts,
            "available_ts": ts if available is None else available}


def checkpoint(variant, count, ts, available=None, source=SOURCE):
    return {"variant": variant, "source": source, "count": count, "ts": ts,
            "available_ts": ts if available is None else available}


def confirmed(fills, events=None, checkpoints=(), side="long", qty="2", entry="100",
              entry_fee="0.1"):
    return {
        "schema": SCHEMA, "fill_mode": "confirmed", "run_id": "syn-" + side, "side": side,
        "qty": qty, "entry": entry, "entry_fee": entry_fee,
        "events": PRICES if events is None else events,
        "fill_sources": [SOURCE], "fills": list(fills), "fill_checkpoints": list(checkpoints),
    }


PRICES = [tick(1, "105"), tick(2, "111"), tick(3, "121")]
F1 = fill("full", "F1", 1, "2", "120", "0.048", 30)
P1 = fill("partial", "P1", 1, "1", "110", "0.022", 20)
P2 = fill("partial", "P2", 2, "1", "120", "0.024", 30)


def ids(report):
    return [e["id"] for e in report["executions"]]


def codes(report):
    return [r["code"] for r in report["reasons"]]


def net(report):
    return report["stage1"]["total_net"]


class Modes(unittest.TestCase):
    def test_mode_is_mandatory_and_exclusive(self):
        for mutate, code in [
            (lambda s: s.pop("fill_mode"), "FILL_MODE"),
            (lambda s: s.update(fill_mode="auto"), "FILL_MODE"),
            (lambda s: s.update(fills=[]), "MODE_FIELDS"),
            (lambda s: s.update(fill_sources=[SOURCE]), "MODE_FIELDS"),
        ]:
            scenario = modeled(PRICES)
            mutate(scenario)
            with self.assertRaises(ReplayInputError) as caught:
                replay(scenario, 30)
            self.assertEqual(caught.exception.code, code)
        for key in ("plans", "fee_rates"):
            scenario = confirmed([F1])
            scenario[key] = {}
            with self.assertRaises(ReplayInputError) as caught:
                replay(scenario, 30)
            self.assertEqual(caught.exception.code, "MODE_FIELDS")
        with self.assertRaises(ReplayInputError) as caught:
            replay(modeled(PRICES), 30, max_checkpoint_age=5)
        self.assertEqual(caught.exception.code, "MODE_FIELDS")

    def test_same_amounts_but_results_cannot_be_confused(self):
        first = replay(modeled(PRICES), 30)
        second = replay(confirmed([F1, P1, P2]), 30)
        # Одинаковая экономика: числа совпадают, пометки режима — нет.
        self.assertEqual(first["difference"]["partial_minus_full"], "-9.998")
        self.assertEqual(second["difference"]["partial_minus_full"], "-9.998")
        for out, mode, basis, prefix, status in [
                (first, "modeled", "modeled_from_price", "modeled:", "modeled"),
                (second, "confirmed", "confirmed_report", "confirmed:", "confirmed")]:
            self.assertEqual(out["schema"], RESULT_SCHEMA)
            self.assertEqual(out["fill_mode"], mode)
            self.assertEqual(out["difference"]["fill_mode"], mode)
            for name in ("full", "partial"):
                report = out["variants"][name]
                self.assertEqual(report["fill_mode"], mode)
                self.assertEqual(report["remaining"]["status"], status)
                for entry in report["executions"] + report["remaining"]["ledger"]:
                    self.assertEqual(entry["basis"], basis)
                    self.assertTrue(entry["id"].startswith(prefix))
                for entry in out["stage1_calls"][0]["args"][name]:
                    self.assertTrue(entry["id"].startswith(prefix))
        self.assertNotEqual(first, second)
        self.assertEqual(FILL_MODES, ("confirmed", "modeled"))

    def test_prices_never_change_remaining_in_confirmed_mode(self):
        wild = [tick(1, "500"), bar(2, "1", "900", "100"), tick(3, "121")]
        out = replay(confirmed([P1], events=wild), 30)
        self.assertEqual(out["variants"]["full"]["remaining"],
                         {"qty": "2", "status": "confirmed", "complete_through": None,
                          "streams": [{"source": SOURCE, "fills": 0, "last_seq": None,
                                       "required_count": 0, "checkpoints": 0, "checkpoint": None}],
                          "ledger": []})
        self.assertEqual(out["variants"]["full"]["executions"], [])
        self.assertEqual(out["variants"]["partial"]["remaining"]["qty"], "1")
        # В модельном режиме те же цены закрыли бы обе позиции.
        self.assertEqual(replay(modeled(wild), 30)["variants"]["full"]["remaining"]["qty"], "0")


class ConfirmedFills(unittest.TestCase):
    def test_final_and_ledger(self):
        out = replay(confirmed([F1, P1, P2]), 30)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual((full["outcome"], part["outcome"]), ("known", "known"))
        self.assertEqual((net(full), net(part)), ("39.852", "29.854"))
        self.assertEqual(out["difference"], {
            "status": "final", "partial_minus_full": "-9.998", "reasons": [],
            "stage1_call": 0, "mark_used": False, "fill_mode": "confirmed"})
        self.assertEqual(part["executions"][0], {
            "id": "confirmed:P1", "basis": "confirmed_report", "fill_id": "P1",
            "origin": {"source": SOURCE, "record": "row-P1"}, "seq": 1,
            "qty": "1", "price": "110", "fee": "0.022", "ts": 20, "available_ts": 20,
            "copies": 1})
        self.assertEqual(part["remaining"]["ledger"], [
            {"id": "confirmed:P1", "basis": "confirmed_report", "qty": "1", "remaining_after": "1",
             "known_at": 20,
             "data": {"origin": {"source": SOURCE, "record": "row-P1"}, "fill_seq": 1, "ts": 20,
                      "path": "fills[1]", "available_ts": 20, "cross_source_tie": False,
                      "evidence": [{"path": "fills[1]", "available_ts": 20}]}},
            {"id": "confirmed:P2", "basis": "confirmed_report", "qty": "1", "remaining_after": "0",
             "known_at": 30,
             "data": {"origin": {"source": SOURCE, "record": "row-P2"}, "fill_seq": 2, "ts": 30,
                      "path": "fills[2]", "available_ts": 30, "cross_source_tie": False,
                      "evidence": [{"path": "fills[2]", "available_ts": 30}]}}])
        self.assertEqual(out["as_of"]["visible_fills"], 3)

    def test_estimate_before_later_fills(self):
        out = replay(confirmed([F1, P1, P2]), 25)
        self.assertEqual(net(out["variants"]["full"]), "21.9")
        self.assertEqual(net(out["variants"]["partial"]), "20.878")
        self.assertEqual(out["difference"]["status"], "estimate")
        self.assertEqual(out["difference"]["partial_minus_full"], "-1.022")

    def test_short(self):
        fills = [fill("full", "F1", 1, "2", "80", "0.032", 30),
                 fill("partial", "P1", 1, "1", "90", "0.018", 20),
                 fill("partial", "P2", 2, "1", "80", "0.016", 30)]
        out = replay(confirmed(fills, side="short"), 30)
        self.assertEqual(net(out["variants"]["full"]), "39.868")
        self.assertEqual(net(out["variants"]["partial"]), "29.866")
        self.assertEqual(out["difference"]["partial_minus_full"], "-10.002")

    def test_late_delivery_in_the_middle_is_a_gap_then_recovers(self):
        late = [F1, dict(P1, available_ts=70), P2]
        out = replay(confirmed(late), 30)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual(part["reasons"][0]["missing_seq"], [[1, 1]])
        self.assertEqual(ids(part), ["confirmed:P2"])
        self.assertEqual((part["remaining"]["qty"], part["remaining"]["status"]),
                         ("1", "upper_bound"))
        self.assertEqual(part["stage1"]["status"], "unknown")
        self.assertEqual(part["stage1"]["realized_gross"], "20")
        self.assertIsNone(net(part))
        self.assertIsNone(part["stage1_mark"])
        # Другая альтернатива определена и сохранена.
        self.assertEqual((full["outcome"], full["stage1"]["status"], net(full)),
                         ("known", "final", "39.852"))
        self.assertEqual(out["difference"]["status"], "unknown")
        self.assertEqual(out["difference"]["reasons"][0]["variant"], "partial")
        self.assertEqual(replay(confirmed(late), 69), out | {"cutoff": 69, "mark": dict(
            out["mark"], age=39)})
        recovered = replay(confirmed(late), 70)
        self.assertEqual(recovered["difference"]["partial_minus_full"], "-9.998")
        self.assertEqual(recovered["variants"]["partial"]["executions"][0]["available_ts"], 70)

    def test_late_delivery_at_the_tail_needs_a_checkpoint(self):
        late = [F1, P1, dict(P2, available_ts=70)]
        blind = replay(confirmed(late), 30)["variants"]["partial"]
        self.assertEqual((blind["outcome"], blind["remaining"]["qty"]), ("known", "1"))
        self.assertIsNone(blind["remaining"]["complete_through"])
        seen = replay(confirmed(late, checkpoints=[checkpoint("partial", 2, 30)]), 30)
        part = seen["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual(part["reasons"][0]["missing_seq"], [[2, 2]])
        self.assertEqual(seen["variants"]["full"]["outcome"], "known")
        earlier = replay(confirmed(late, checkpoints=[checkpoint("partial", 1, 25)]), 30)
        part = earlier["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertEqual(part["remaining"]["complete_through"], 25)
        self.assertEqual(part["remaining"]["streams"][0]["checkpoint"], {
            "ts": 25, "count": 1, "available_ts": 25, "copies": 1,
            "evidence": [{"path": "fill_checkpoints[0]", "available_ts": 25}]})

    def test_checkpoint_age_rule(self):
        scenario = confirmed([F1, P1, P2], checkpoints=[checkpoint("partial", 2, 30)])
        out = replay(scenario, 40, max_checkpoint_age=10)
        self.assertEqual(out["variants"]["partial"]["outcome"], "known")
        self.assertEqual(codes(out["variants"]["full"]), ["COMPLETENESS_STALE"])
        self.assertEqual(out["variants"]["full"]["reasons"][0]["sources"],
                         [{"source": SOURCE, "age": None}])
        out = replay(scenario, 41, max_checkpoint_age=10)
        self.assertEqual(codes(out["variants"]["partial"]), ["COMPLETENESS_STALE"])
        self.assertEqual(out["variants"]["partial"]["reasons"][0]["sources"],
                         [{"source": SOURCE, "age": 11}])
        # Закрыто полностью, но исход неизвестен: в этап 1 не передаётся.
        self.assertFalse(out["variants"]["partial"]["stage1_passed"])
        self.assertIsNone(out["variants"]["partial"]["stage1"])

    def test_exact_repeat_counts_once(self):
        base = replay(confirmed([F1, P1, P2]), 30)
        again = replay(confirmed([F1, P1, P2, dict(P1, available_ts=28),
                                  dict(P1, qty="1.0", price="110.00")]), 30)
        part = again["variants"]["partial"]
        self.assertEqual(part["executions"][0]["copies"], 3)
        self.assertEqual(part["executions"][0]["available_ts"], 20)
        self.assertEqual(part["stage1"], base["variants"]["partial"]["stage1"])
        self.assertEqual(again["difference"], base["difference"])
        self.assertEqual(again["stage1_calls"], base["stage1_calls"])

    def test_repeat_with_other_content_is_not_counted(self):
        out = replay(confirmed([F1, P1, P2, dict(P1, qty="2")]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_CONFLICT"])
        self.assertEqual(part["reasons"][0]["paths"], ["fills[1]", "fills[3]"])
        self.assertEqual(ids(part), ["confirmed:P2"])
        self.assertEqual(part["remaining"]["status"], "upper_bound")
        self.assertEqual(net(out["variants"]["full"]), "39.852")
        self.assertEqual(reproduce(out), [])

    def test_same_id_in_two_variants_spoils_both(self):
        out = replay(confirmed([F1, P1, dict(P2, fill_id="F1")]), 30)
        self.assertEqual(codes(out["variants"]["full"]), ["FILL_CONFLICT"])
        self.assertEqual(codes(out["variants"]["partial"]), ["FILL_CONFLICT"])
        self.assertEqual(ids(out["variants"]["partial"]), ["confirmed:P1"])

    def test_same_seq_for_two_ids(self):
        out = replay(confirmed([F1, P1, dict(P2, seq=1)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_CONFLICT"])
        self.assertEqual(part["reasons"][0]["fill_ids"], ["P1", "P2"])
        self.assertEqual(part["executions"], [])
        self.assertEqual(out["variants"]["full"]["outcome"], "known")

    def test_undeclared_origin(self):
        out = replay(confirmed([F1, P1, fill("partial", "P2", 2, "1", "120", "0.024", 30,
                                             source="somewhere")]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["ORIGIN_UNDECLARED"])
        self.assertEqual(part["reasons"][0]["source"], "somewhere")
        self.assertEqual(ids(part), ["confirmed:P1"])
        self.assertEqual(out["variants"]["full"]["stage1"]["status"], "final")

    def test_invalid_record_spoils_only_its_variant(self):
        for bad, error in [(dict(P2, price="-1"), "FORMAT"), (dict(P2, qty=1), "TYPE"),
                           (dict(P2, extra=1), "FIELDS"), (dict(P2, ts=31), "AVAILABILITY"),
                           (dict(P2, fill_id="a b"), "ID_FORMAT"), (dict(P2, qty="0"), "RANGE")]:
            out = replay(confirmed([F1, P1, bad]), 30)
            part = out["variants"]["partial"]
            self.assertEqual(part["reasons"][0]["code"], "FILL_INVALID")
            self.assertEqual(part["reasons"][0]["error"], error)
            self.assertEqual(ids(part), ["confirmed:P1"])
            self.assertEqual(net(out["variants"]["full"]), "39.852")
            self.assertEqual(reproduce(out), [])

    def test_record_without_variant_is_refused(self):
        for bad in (dict(P2, variant="both"), {"available_ts": 1}):
            with self.assertRaises(ReplayInputError) as caught:
                replay(confirmed([F1, bad]), 30)
            self.assertEqual(caught.exception.code, "VARIANT")

    def test_overfill(self):
        out = replay(confirmed([F1, P1, P2, fill("partial", "P3", 3, "0.5", "125", "0.01", 30)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["OVERFILL"])
        self.assertEqual(part["reasons"][0]["confirmed_qty"], "2.5")
        self.assertEqual(part["remaining"]["qty"], None)
        self.assertEqual(part["remaining"]["status"], "unknown")
        self.assertEqual((part["stage1_passed"], part["stage1"]), (False, None))
        self.assertEqual(out["stage1_calls"][0]["args"]["partial"], [])
        self.assertEqual(out["stage1_calls"][0]["placeholders"], ["partial"])
        self.assertEqual(out["stage1_calls"][0]["reads"], ["full"])
        self.assertEqual(net(out["variants"]["full"]), "39.852")
        self.assertEqual(out["difference"]["status"], "unknown")

    def test_full_contract_of_stage1(self):
        out = replay(confirmed([fill("full", "F1", 1, "1", "120", "0.024", 30), P1, P2]), 30)
        full = out["variants"]["full"]
        self.assertEqual(codes(full), ["STAGE1_FULL_CONTRACT"])
        self.assertEqual((full["remaining"]["qty"], full["remaining"]["status"]), ("1", "confirmed"))
        self.assertIsNone(full["stage1"])
        self.assertEqual(net(out["variants"]["partial"]), "29.854")
        two = replay(confirmed([fill("full", "F1", 1, "1", "120", "0.024", 30),
                                fill("full", "F2", 2, "1", "121", "0.024", 30)]), 30)
        self.assertEqual(codes(two["variants"]["full"]), ["STAGE1_FULL_CONTRACT"])
        self.assertEqual(two["variants"]["full"]["remaining"]["qty"], "0")

    def test_checkpoint_conflicts(self):
        cases = [
            [checkpoint("partial", 2, 30), checkpoint("partial", 1, 35)],
            [checkpoint("partial", 2, 25)],          # P2 исполнен в 30, а учтён к 25
            [checkpoint("partial", 1, 35)],          # P2 исполнен в 30, а к 35 не учтён
        ]
        for points in cases:
            out = replay(confirmed([F1, P1, P2], checkpoints=points), 40)
            part = out["variants"]["partial"]
            self.assertEqual(codes(part), ["CHECKPOINT_CONFLICT"], points)
            self.assertIsNone(part["remaining"]["complete_through"])
            self.assertEqual(out["variants"]["full"]["outcome"], "known")
        out = replay(confirmed([F1, P1, P2], checkpoints=[
            checkpoint("partial", 2, 30, source="somewhere"), dict(checkpoint("full", 1, 30), count=-1)]), 40)
        self.assertEqual(codes(out["variants"]["partial"]), ["ORIGIN_UNDECLARED"])
        self.assertEqual(codes(out["variants"]["full"]), ["FILL_INVALID"])

    def test_order_of_records_does_not_matter(self):
        records = [F1, P1, P2, dict(P1, available_ts=28)]
        base = replay(confirmed(records, checkpoints=[checkpoint("partial", 2, 30)]), 30)
        rng = random.Random(7)
        for _ in range(20):
            mixed = records[:]
            rng.shuffle(mixed)
            events = PRICES[:]
            rng.shuffle(events)
            out = replay(confirmed(mixed, events=events,
                                   checkpoints=[checkpoint("partial", 2, 30)]), 30)
            for name in ("full", "partial"):
                self.assertEqual(out["variants"][name]["stage1"], base["variants"][name]["stage1"])
                self.assertEqual(ids(out["variants"][name]), ids(base["variants"][name]))
            self.assertEqual(out["difference"], base["difference"])
            self.assertEqual(out["mark"], base["mark"])

    def test_invisible_records_are_not_read(self):
        base = replay(confirmed([F1, P1]), 25)
        junk = [{"available_ts": 26}, {"available_ts": 99, "variant": 5, "qty": object()}]
        scenario = confirmed([F1, P1] + junk, checkpoints=[{"available_ts": 26, "count": "x"}])
        out = replay(scenario, 25)
        self.assertEqual(out, base)
        other = replay(confirmed([F1, P1, dict(P2, qty="0.5", price="1", available_ts=26)]), 25)
        self.assertEqual(other, base)


class ModeledFills(unittest.TestCase):
    def test_target_path_final(self):
        out = replay(modeled(PRICES), 30)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(ids(full), ["modeled:syn-long:full:FT"])
        self.assertEqual(ids(part), ["modeled:syn-long:partial:PT1", "modeled:syn-long:partial:PT2"])
        self.assertEqual([e["fee"] for e in part["executions"]], ["0.022", "0.024"])
        self.assertEqual((net(full), net(part)), ("39.852", "29.854"))
        self.assertEqual(part["remaining"]["ledger"], [
            {"id": "modeled:syn-long:partial:PT1", "basis": "modeled_from_price", "qty": "1",
             "remaining_after": "1", "known_at": 20,
             "data": {"events_seq": [2, 2], "known_at": 20}},
            {"id": "modeled:syn-long:partial:PT2", "basis": "modeled_from_price", "qty": "1",
             "remaining_after": "0", "known_at": 30,
             "data": {"events_seq": [3, 3], "known_at": 30}}])

    def test_stop_path_and_tick_beyond_stop(self):
        out = replay(modeled([tick(1, "111"), tick(2, "89")]), 20)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(full["executions"][0]["price"], "89")
        self.assertEqual(net(full), "-22.189")
        self.assertEqual(net(part), "-1.1665")
        self.assertEqual(out["difference"]["partial_minus_full"], "21.0225")

    def test_short(self):
        out = replay(modeled([tick(1, "89"), tick(2, "79")], side="short"), 20)
        self.assertEqual(net(out["variants"]["full"]), "39.868")
        self.assertEqual(net(out["variants"]["partial"]), "29.866")
        stop = replay(modeled([bar(1, "95", "111", "100")], side="short"), 10)
        self.assertEqual(stop["variants"]["full"]["executions"][0]["price"], "110")
        self.assertEqual(net(stop["variants"]["full"]), "-20.21")
        touch = replay(modeled([tick(1, "90")], side="short"), 10)
        self.assertEqual(codes(touch["variants"]["partial"]), ["TOUCH_UNCONFIRMED"])

    def test_touch_then_trade_through(self):
        out = replay(modeled([tick(1, "105"), tick(2, "110")]), 20)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["TOUCH_UNCONFIRMED"])
        self.assertEqual(len(part["possible"]), 2)
        self.assertIsNone(net(part))
        self.assertEqual(net(out["variants"]["full"]), "19.9")
        later = replay(modeled([tick(1, "105"), tick(2, "110"), tick(3, "111")]), 30)
        part = later["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertEqual([r["code"] for r in part["resolved"]], ["TOUCH_UNCONFIRMED"])
        self.assertEqual((part["executions"][0]["first_seq"], part["executions"][0]["confirmed_seq"]),
                         (2, 3))

    def test_target_and_stop_in_one_bar(self):
        out = replay(modeled([bar(1, "89", "121", "100")]), 10)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(codes(full), ["ORDER_AMBIGUOUS"])
        self.assertEqual(len(part["possible"]), 3)
        # Бесспорных исполнений нет: пустой список передан в этап 1 по-настоящему.
        self.assertEqual(out["stage1_calls"][0]["args"]["full"], [])
        self.assertEqual(out["stage1_calls"][0]["placeholders"], [])
        self.assertEqual(full["stage1_scope"], "undisputed_only")
        self.assertIsNone(out["difference"]["partial_minus_full"])
        only = replay(modeled([bar(1, "90", "111", "100")]), 10)
        self.assertEqual(only["variants"]["full"]["outcome"], "known")
        self.assertEqual(net(only["variants"]["full"]), "-20.19")
        self.assertEqual(codes(only["variants"]["partial"]), ["ORDER_AMBIGUOUS"])

    def test_missing_price_data(self):
        events = [tick(1, "111"), tick(2, "121", available=100), tick(3, "115")]
        out = replay(modeled(events), 50)
        self.assertEqual(codes(out["variants"]["full"]), ["MISSING_DATA"])
        self.assertEqual(ids(out["variants"]["partial"]), ["modeled:syn-long:partial:PT1"])
        self.assertEqual(out["variants"]["partial"]["remaining"]["status"], "upper_bound")
        back = replay(modeled(events), 100)
        self.assertEqual(back["difference"]["partial_minus_full"], "-9.998")
        # Исполнение по наблюдению 2 стало известно только в 100.
        self.assertEqual(back["variants"]["full"]["executions"][0]["known_at"], 100)
        self.assertEqual(back["variants"]["partial"]["executions"][0]["known_at"], 10)
        gone = replay(modeled([tick(1, "105"), bar(2, "80", "85", "82")]), 20)
        self.assertEqual(codes(gone["variants"]["full"]), ["STOP_PRICE_UNOBSERVED"])
        after = replay(modeled([tick(1, "111"), tick(2, "121"), tick(3, None), tick(5, "60")]), 50)
        self.assertEqual(len(after["as_of"]["missing"]), 2)
        self.assertEqual(after["difference"]["status"], "final")

    def test_event_order_and_repeats(self):
        base = replay(modeled(PRICES), 40)
        rng = random.Random(11)
        for _ in range(10):
            events = PRICES + [dict(PRICES[1], available_ts=35), dict(PRICES[2], price="121.0")]
            rng.shuffle(events)
            out = replay(modeled(events), 40)
            self.assertEqual(out["variants"], base["variants"])
            self.assertEqual(out["difference"], base["difference"])
            self.assertEqual(out["as_of"]["duplicates"], [
                {"seq": 2, "copies": 2, "identical": True},
                {"seq": 3, "copies": 2, "identical": True}])

    def test_conflicting_repeat_of_observation(self):
        events = [tick(1, "111"), tick(2, "115"), dict(tick(2, "89"), available_ts=25), tick(3, "121")]
        early = replay(modeled(events), 20)
        self.assertEqual(early["as_of"]["missing"], [])
        out = replay(modeled(events), 30)
        self.assertEqual([(g["code"], g["from_seq"]) for g in out["as_of"]["missing"]],
                         [("CONFLICTING_DUPLICATE", 2)])
        self.assertEqual(out["variants"]["full"]["reasons"][0]["code"], "CONFLICTING_DUPLICATE")
        self.assertEqual(ids(out["variants"]["partial"]), ["modeled:syn-long:partial:PT1"])
        self.assertEqual(out["mark"]["price"], "121")
        self.assertIsNone(out["variants"]["partial"]["stage1_mark"])
        closed = [tick(1, "121"), tick(2, "115"), tick(2, "89")]
        self.assertEqual(replay(modeled(closed), 20)["difference"]["status"], "final")

    def test_invalid_plan_spoils_only_its_variant(self):
        for bad, error in [
            ([order("PT1", "target", "3", "110")], "OVERSELL"),
            ([order("PT1", "target", "1", "110"), order("PS", "stop", "2", "110")], "PLAN_SIDES"),
            ([order("PT1", "limit", "1", "110")], "KIND"),
            ([order("A", "target", "1", "110"), order("A", "target", "1", "111")], "ID_DUPLICATE"),
            ([{"order_id": "A", "kind": "target", "qty": "1", "price": "110"}], "MISSING"),
        ]:
            out = replay(modeled(PRICES, partial=bad), 30)
            part = out["variants"]["partial"]
            self.assertEqual(codes(part), ["PLAN_INVALID"])
            self.assertEqual(part["reasons"][0]["error"], error)
            self.assertEqual((part["stage1"], part["remaining"]["qty"]), (None, None))
            self.assertEqual(net(out["variants"]["full"]), "39.852")
            self.assertEqual(out["difference"]["status"], "unknown")
            self.assertEqual(reproduce(out), [])
        out = replay(modeled(PRICES, full=[order("FT", "target", "1", "120")]), 30)
        self.assertEqual(out["variants"]["full"]["reasons"][0]["error"], "FULL_QTY")
        self.assertEqual(net(out["variants"]["partial"]), "29.854")


class EqualPriority(unittest.TestCase):
    def test_tie_changes_volume(self):
        plan = [order("A", "target", "1", "110"), order("B", "target", "2", "110")]
        out = replay(modeled([tick(1, "111")], partial=plan), 10)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["EQUAL_PRIORITY"])
        self.assertEqual(part["reasons"][0]["orders"], ["A", "B"])
        self.assertEqual(part["executions"], [])
        branches = sorted(sorted((e["id"].rsplit(":", 1)[1], e["qty"]) for e in branch)
                          for branch in part["possible"])
        self.assertEqual(branches, [[("A", "1"), ("B", "1")], [("B", "2")]])
        self.assertIsNone(net(part))
        self.assertEqual(out["variants"]["full"]["outcome"], "known")

    def test_priority_decides_and_list_position_does_not(self):
        for plan in ([order("A", "target", "1", "110", 0), order("B", "target", "2", "110", 1)],
                     [order("B", "target", "2", "110", 1), order("A", "target", "1", "110", 0)]):
            part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
            self.assertEqual(part["outcome"], "known")
            self.assertEqual(sorted((e["order_id"], e["qty"]) for e in part["executions"]),
                             [("A", "1"), ("B", "1")])
        plan = [order("A", "target", "1", "110", 5), order("B", "target", "2", "110", 1)]
        part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual([(e["order_id"], e["qty"]) for e in part["executions"]], [("B", "2")])

    def test_tie_changes_only_id(self):
        plan = [order("A", "target", "2", "120"), order("B", "target", "2", "120")]
        out = replay(modeled([tick(1, "121")], full=plan), 10)
        full = out["variants"]["full"]
        self.assertEqual(codes(full), ["EQUAL_PRIORITY"])
        self.assertEqual(sorted(b[0]["id"] for b in full["possible"]),
                         ["modeled:syn-long:full:A", "modeled:syn-long:full:B"])
        call = out["stage1_calls"][full["stage1_call"]]
        self.assertEqual((call["args"]["full"], call["args"]["mark"], call["reads"]), ([], None, ["full"]))
        self.assertEqual(full["stage1"]["status"], "unknown")

    def test_tie_without_consequence_is_not_a_refusal(self):
        plan = [order("A", "target", "1", "110"), order("B", "target", "1", "110")]
        part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["reasons"], part["resolved"]), ("known", [], []))
        self.assertEqual(part["remaining"]["qty"], "0")

    def test_many_ties_are_bounded(self):
        # Восемь равных заявок, объёма хватает всем: порядок не важен, отказа нет.
        plan = [order("T%d" % n, "target", "0.25", "110") for n in range(8)]
        part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["qty"]), ("known", "0"))
        self.assertEqual(len(part["executions"]), 8)
        # Объёма не хватает, перестановок 8! — перебор не выполняется, явный отказ.
        plan = [order("T%d" % n, "target", "0.3", "110") for n in range(8)]
        out = replay(modeled([tick(1, "111"), tick(2, "121")], partial=plan), 20)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["EQUAL_PRIORITY"])
        self.assertEqual(part["reasons"][0]["seq"], 1)
        self.assertEqual(len(part["reasons"][0]["orders"]), 8)
        self.assertEqual(part["executions"], [])
        self.assertEqual(net(out["variants"]["full"]), "39.852")
        self.assertEqual(reproduce(out), [])
        # Пять равных заявок (120 порядков) ещё перебираются.
        plan = [order("T%d" % n, "target", "0.5", "110") for n in range(5)]
        part = replay(modeled([tick(1, "111")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual(codes(part), ["EQUAL_PRIORITY"])
        self.assertEqual(len(part["possible"]), 5)

    def test_tied_stops_long_and_short(self):
        for side, stop, price in (("long", "90", "89"), ("short", "110", "111")):
            plan = [order("S1", "stop", "1", stop), order("S2", "stop", "2", stop)]
            part = replay(modeled([tick(1, price)], side=side, partial=plan), 10)["variants"]["partial"]
            self.assertEqual(codes(part), ["EQUAL_PRIORITY"])
            self.assertEqual(len(part["possible"]), 2)

    def test_nearer_level_first_regardless_of_priority(self):
        plan = [order("FAR", "target", "2", "115", 0), order("NEAR", "target", "1", "110", 9)]
        part = replay(modeled([tick(1, "116")], partial=plan), 10)["variants"]["partial"]
        self.assertEqual([(e["order_id"], e["qty"]) for e in part["executions"]],
                         [("NEAR", "1"), ("FAR", "1")])


def exact_net(side, qty, entry, entry_fee, fills, mark):
    sign = 1 if side == "long" else -1
    qty, entry = Fraction(qty), Fraction(entry)
    total, rest = -Fraction(entry_fee), qty
    for part, price, fee in fills:
        total += sign * Fraction(part) * (Fraction(price) - entry) - Fraction(fee)
        rest -= Fraction(part)
    return total + sign * rest * (Fraction(mark) - entry)


LONG_QTY = "3.000000000000000000000000000000000000007"
LONG_PART = "1.123456789012345678901234567890123456789"
LONG_ENTRY = "100.000000000000000000000000000000000000001"
LONG_FEE = "0.000000000000000000000000000000000000000123456789"
HOSTILE = [
    decimal.Context(prec=1, rounding=decimal.ROUND_UP),
    decimal.Context(prec=3, rounding=decimal.ROUND_DOWN, Emax=3, Emin=-3,
                    traps=[decimal.Inexact, decimal.Rounded, decimal.Subnormal,
                           decimal.Overflow, decimal.Underflow, decimal.Clamped]),
    decimal.Context(prec=28, rounding=decimal.ROUND_CEILING, traps=[]),
]


class Precision(unittest.TestCase):
    def under_contexts(self, scenario, cutoff):
        base = replay(scenario, cutoff)
        for context in HOSTILE:
            with decimal.localcontext(context) as active:
                before = (active.prec, active.rounding, active.Emax, active.Emin,
                          dict(active.flags), dict(active.traps))
                out = replay(scenario, cutoff)
                after = (active.prec, active.rounding, active.Emax, active.Emin,
                         dict(active.flags), dict(active.traps))
            self.assertEqual(before, after)
            self.assertEqual(json.dumps(out, sort_keys=True), json.dumps(base, sort_keys=True))
        return base

    def test_confirmed_long_decimals_both_sides(self):
        for side, exit_price in (("long", "120.999999999999999999999999999999999999999"),
                                 ("short", "79.000000000000000000000000000000000000003")):
            mark = "107.123456789012345678901234567890123456789"
            fills = [fill("full", "F1", 1, LONG_QTY, exit_price, LONG_FEE, 30),
                     fill("partial", "P1", 1, LONG_PART, exit_price, LONG_FEE, 20),
                     fill("partial", "P2", 2, LONG_PART, mark, "0", 30)]
            scenario = confirmed(fills, events=[tick(1, "105"), tick(2, "111"), tick(3, mark)],
                                 side=side, qty=LONG_QTY, entry=LONG_ENTRY, entry_fee=LONG_FEE)
            out = self.under_contexts(scenario, 30)
            full = exact_net(side, LONG_QTY, LONG_ENTRY, LONG_FEE,
                             [(LONG_QTY, exit_price, LONG_FEE)], mark)
            part = exact_net(side, LONG_QTY, LONG_ENTRY, LONG_FEE,
                             [(LONG_PART, exit_price, LONG_FEE), (LONG_PART, mark, "0")], mark)
            self.assertEqual(Fraction(net(out["variants"]["full"])), full)
            self.assertEqual(Fraction(net(out["variants"]["partial"])), part)
            self.assertEqual(Fraction(out["difference"]["partial_minus_full"]), part - full)
            self.assertEqual(out["difference"]["status"], "estimate")
            rest = Fraction(LONG_QTY) - 2 * Fraction(LONG_PART)
            self.assertEqual(Fraction(out["variants"]["partial"]["remaining"]["qty"]), rest)
            self.assertEqual(out["variants"]["partial"]["executions"][0]["qty"], LONG_PART)

    def test_modeled_levels_that_differ_in_the_last_digit(self):
        tail = "0000000000000000000000000000"
        for side, level, through, touch, miss in (
                ("long", "120." + tail + "2", "120." + tail + "3", "120." + tail + "2", "120." + tail + "1"),
                ("short", "80." + tail + "2", "80." + tail + "1", "80." + tail + "2", "80." + tail + "3")):
            stop = "90" if side == "long" else "110"
            plan = [order("FT", "target", "2", level), order("FS", "stop", "2", stop)]
            for price, expected in ((through, ("known", ["modeled:syn-%s:full:FT" % side])),
                                    (touch, ("unknown", [])), (miss, ("known", []))):
                out = self.under_contexts(modeled([tick(1, price)], side=side, full=plan), 10)
                full = out["variants"]["full"]
                self.assertEqual((full["outcome"], ids(full)), expected, (side, price))
            out = replay(modeled([tick(1, through)], side=side, full=plan), 10)
            fee = Fraction(2) * Fraction(level) * Fraction("0.0002")
            sign = 1 if side == "long" else -1
            self.assertEqual(Fraction(net(out["variants"]["full"])),
                             sign * 2 * (Fraction(level) - 100) - Fraction("0.1") - fee)

    def test_modeled_plan_sides_and_stop_under_contexts(self):
        tail = "000000000000000000000000000001"
        # Цель и стоп различаются в 30-м знаке: план допустим, касание стопа точное.
        plan = [order("FT", "target", "2", "100." + tail.replace("1", "3")),
                order("FS", "stop", "2", "100." + tail)]
        scenario = modeled([tick(1, "100." + tail.replace("1", "2")), tick(2, "100." + tail)],
                           full=plan, partial=[])
        out = self.under_contexts(scenario, 20)
        full = out["variants"]["full"]
        self.assertEqual((full["outcome"], ids(full)), ("known", ["modeled:syn-long:full:FS"]))
        self.assertEqual(full["executions"][0]["price"], "100." + tail)

    def test_number_forms(self):
        for bad in ("1e3", "+1", " 1", "1.", ".5", "NaN", "Infinity", "1_0", "١"):
            out = replay(confirmed([F1, dict(P1, qty=bad)]), 30)
            self.assertEqual(out["variants"]["partial"]["reasons"][0]["error"], "FORMAT", bad)
            with self.assertRaises(ReplayInputError):
                replay(confirmed([F1], qty=bad), 30)


class Stage1Reproduction(unittest.TestCase):
    CASES = [
        (confirmed([F1, P1, P2]), 30),
        (confirmed([F1, P1, P2]), 25),
        (confirmed([F1, P1, P2]), 5),
        (confirmed([F1, dict(P1, available_ts=70), P2]), 30),
        (confirmed([F1, P1, P2, fill("partial", "P3", 3, "1", "125", "0.01", 30)]), 30),
        (confirmed([fill("full", "F1", 1, "1", "120", "0.024", 30), P1]), 30),
        (modeled(PRICES), 30),
        (modeled(PRICES), 25),
        (modeled([tick(1, "111"), bar(2, "89", "121", "100")]), 20),
        (modeled([tick(1, "105"), tick(2, "110")]), 20),
        (modeled([tick(1, "111"), tick(2, None), tick(3, "121")]), 30),
    ]

    def test_report_alone_reproduces_stage1(self):
        for scenario, cutoff in self.CASES:
            out = json.loads(json.dumps(replay(scenario, cutoff)))   # только переданный отчёт
            self.assertEqual(reproduce(out), [])
            for number, call in enumerate(out["stage1_calls"]):
                again = compare(**call["args"])
                for name in call["reads"]:
                    self.assertEqual(again[name], out["variants"][name]["stage1"])
                    self.assertEqual(out["variants"][name]["stage1_call"], number)
                    self.assertEqual(out["variants"][name]["stage1_mark"], call["args"]["mark"])

    def test_unknown_variant_uses_a_separate_call_without_mark(self):
        out = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        self.assertEqual([(c["args"]["mark"], c["reads"], c["placeholders"], c["difference"])
                          for c in out["stage1_calls"]],
                         [("121", ["full"], [], False), (None, ["partial"], [], False)])
        self.assertEqual(out["variants"]["partial"]["stage1"]["status"], "unknown")
        # Один вызов с общей ценой дал бы неизвестному варианту число.
        wrong = compare(**out["stage1_calls"][0]["args"])
        self.assertEqual(wrong["partial"]["status"], "estimate")
        self.assertNotEqual(wrong["partial"], out["variants"]["partial"]["stage1"])

    def test_tampering_is_detected(self):
        common = (
            lambda r: [c["args"]["partial"][0].update(price="111") for c in r["stage1_calls"]],
            lambda r: r["variants"]["full"]["stage1"].update(total_net="1"),
            lambda r: r["difference"].update(partial_minus_full="1", status="final"),
            lambda r: r["variants"]["partial"].update(stage1_call=None),
        )
        # Цена переоценки влияет на результат только при открытом остатке (случай 1).
        with_mark = (lambda r: r["stage1_calls"][0]["args"].update(mark="1"),)
        unknown_only = (lambda r: r["variants"]["partial"].update(stage1_mark="121"),
                        lambda r: r["variants"]["partial"].update(reasons=[]))
        for index, extra in ((0, ()), (1, with_mark), (3, unknown_only)):
            scenario, cutoff = self.CASES[index]
            good = replay(scenario, cutoff)
            self.assertEqual(reproduce(good), [])
            for mutate in common + extra:
                bad = copy.deepcopy(good)
                mutate(bad)
                self.assertNotEqual(reproduce(bad), [])

    def test_confirmed_mode_equals_direct_stage1(self):
        rng = random.Random(20261229)
        for case in range(200):
            side = rng.choice(("long", "short"))
            qty, entry = "%d.%03d" % (rng.randint(1, 9), rng.randint(0, 999)), "%d.5" % rng.randint(50, 150)
            mark = rng.choice([None, "%d.25" % rng.randint(50, 150)])
            full = []
            if rng.random() < 0.5:
                full = [{"id": "F1", "qty": qty, "price": "%d.125" % rng.randint(50, 150), "fee": "0.01"}]
            parts, left = [], Fraction(qty)
            for number in range(rng.randint(0, 3)):
                piece = left * rng.choice((Fraction(1, 4), Fraction(1, 2), Fraction(1)))
                text = "%.6f" % piece
                if Fraction(text) <= 0 or Fraction(text) > left:
                    break
                left -= Fraction(text)
                parts.append({"id": "P%d" % number, "qty": text,
                              "price": "%d.0625" % rng.randint(50, 150), "fee": "0.00%d" % number})
            direct = compare(side, qty, entry, "0.1", full, parts, mark)
            fills = [fill("full", e["id"], 1, e["qty"], e["price"], e["fee"], 5) for e in full]
            fills += [fill("partial", e["id"], n + 1, e["qty"], e["price"], e["fee"], 5)
                      for n, e in enumerate(parts)]
            events = [] if mark is None else [tick(1, mark)]
            out = replay(confirmed(fills, events=events, side=side, qty=qty, entry=entry), 10)
            self.assertEqual(out["variants"]["full"]["stage1"], direct["full"])
            self.assertEqual(out["variants"]["partial"]["stage1"], direct["partial"])
            self.assertEqual(out["difference"]["status"], direct["difference"]["status"])
            self.assertEqual(out["difference"]["partial_minus_full"],
                             direct["difference"]["partial_minus_full"])
            # Числа в stage1_input записаны канонически, значения те же.
            self.assertEqual(
                [(e["id"], Fraction(e["qty"]), Fraction(e["price"]), Fraction(e["fee"]))
                 for e in out["stage1_calls"][0]["args"]["partial"]],
                [("confirmed:" + e["id"], Fraction(e["qty"]), Fraction(e["price"]), Fraction(e["fee"]))
                 for e in parts])
            self.assertEqual(reproduce(out), [])


class NoFuture(unittest.TestCase):
    def test_random_confirmed_streams(self):
        rng = random.Random(42)
        for case in range(150):
            fills, points = [], []
            for name, size in (("full", 1), ("partial", 3)):
                ts = 0
                for seq in range(1, rng.randint(0, size) + 1):
                    ts = rng.randint(1, 60) if rng.random() < 0.2 else ts + rng.randint(0, 20)
                    record = fill(name, "%s%d" % (name[0].upper(), seq), seq,
                                  rng.choice(("0.5", "1", "2")), str(rng.randint(80, 125)), "0.01",
                                  ts, ts + rng.randint(0, 40))
                    fills.append(record)
                    if rng.random() < 0.3:
                        fills.append(dict(record, available_ts=record["available_ts"] + rng.randint(0, 9),
                                          qty=rng.choice((record["qty"], "0.25"))))
                if rng.random() < 0.5:
                    ts = rng.randint(1, 60)
                    points.append(checkpoint(name, rng.randint(0, 3), ts, ts + rng.randint(0, 20)))
                    if rng.random() < 0.4:
                        points.append(checkpoint(name, rng.randint(0, 3), ts + rng.randint(0, 9),
                                                 ts + 9 + rng.randint(0, 20)))
            events = [tick(seq, str(rng.randint(80, 125)), seq * 10 + rng.randint(0, 30))
                      for seq in range(1, rng.randint(1, 6))]
            rng.shuffle(fills)
            side = rng.choice(("long", "short"))
            for cutoff in (0, 15, 30, 45, 60, 100):
                whole = replay(confirmed(fills, events=events, checkpoints=points, side=side), cutoff)
                # Пути записей в результате зависят от позиции, поэтому скрытые
                # записи заменяются пустышками, а не вырезаются.
                hide = lambda items: [r if r["available_ts"] <= cutoff
                                      else {"available_ts": cutoff + 1} for r in items]
                cut = replay(confirmed(hide(fills), events=hide(events),
                                       checkpoints=hide(points), side=side), cutoff)
                self.assertEqual(whole, cut)
                self.assertEqual(reproduce(whole), [])
                self.invariants(whole)

    def test_random_modeled_streams(self):
        rng = random.Random(20261229)
        for case in range(300):
            events = []
            for seq in range(1, rng.randint(2, 9)):
                if rng.random() < 0.5:
                    events.append(tick(seq, str(rng.randint(84, 126))))
                else:
                    low, close, high = sorted(rng.randint(84, 126) for _ in range(3))
                    events.append(bar(seq, str(low), str(high), str(close)))
            side = "long" if case % 2 == 0 else "short"
            for cut in range(0, len(events) + 1):
                cutoff = cut * 10 + 3
                whole = replay(modeled(events, side=side), cutoff)
                self.assertEqual(whole, replay(modeled(events[:cut], side=side), cutoff))
                self.assertEqual(reproduce(whole), [])
                self.invariants(whole)

    def invariants(self, out):
        unknown = False
        for name in ("full", "partial"):
            report = out["variants"][name]
            self.assertEqual(report["outcome"] == "unknown", bool(report["reasons"]))
            if report["outcome"] == "unknown":
                unknown = True
                self.assertIsNone(report["stage1_mark"])
                if report["stage1"] is not None:
                    self.assertEqual(report["stage1"]["status"], "unknown")
                    self.assertIsNone(report["stage1"]["total_net"])
            if report["remaining"]["qty"] is not None:
                self.assertGreaterEqual(Fraction(report["remaining"]["qty"]), 0)
                closed = sum(Fraction(step["qty"]) for step in report["remaining"]["ledger"])
                self.assertEqual(Fraction(report["remaining"]["qty"]), 2 - closed)
        if unknown:
            self.assertEqual(out["difference"]["status"], "unknown")
            self.assertIsNone(out["difference"]["partial_minus_full"])


class Rejection(unittest.TestCase):
    def reject(self, code, mutate, cutoff=100, make=lambda: modeled([tick(1, "105"), tick(2, "106")])):
        scenario = make()
        mutate(scenario)
        with self.assertRaises(ReplayInputError) as caught:
            replay(scenario, cutoff)
        self.assertEqual(caught.exception.code, code)

    def test_scenario(self):
        for make in (lambda: modeled([tick(1, "105"), tick(2, "106")]), lambda: confirmed([F1, P1])):
            self.reject("SCHEMA", lambda s: s.update(schema="enot-twins-replay/2"), make=make)
            self.reject("FIELDS", lambda s: s.update(extra=1), make=make)
            self.reject("MISSING", lambda s: s.pop("side"), make=make)
            self.reject("SIDE", lambda s: s.update(side="buy"), make=make)
            self.reject("TYPE", lambda s: s.update(qty=2), make=make)
            self.reject("FORMAT", lambda s: s.update(entry="-1"), make=make)
            self.reject("RANGE", lambda s: s.update(qty="0"), make=make)
            self.reject("ID_FORMAT", lambda s: s.update(run_id="a b"), make=make)
        self.reject("SOURCES", lambda s: s.update(fill_sources=[]), make=lambda: confirmed([F1]))
        self.reject("TYPE", lambda s: s.update(fills={}), make=lambda: confirmed([F1]))
        self.reject("MISSING", lambda s: s["plans"].pop("full"))

    def test_events(self):
        self.reject("TS_ORDER", lambda s: s["events"][1].update(ts=5))
        self.reject("AVAILABILITY", lambda s: s["events"][1].update(available_ts=19))
        self.reject("EVENT_TYPE", lambda s: s["events"][0].update(type="trade"))
        self.reject("FIELDS", lambda s: s["events"][0].update(volume="1"))
        self.reject("TYPE", lambda s: s["events"][0].update(price=105.0))
        self.reject("MISSING", lambda s: s["events"][0].pop("available_ts"))
        self.reject("BAR_RANGE", lambda s: s["events"].append(bar(3, "110", "105", "107")))
        self.reject("BAR_RANGE", lambda s: s["events"].append(bar(3, "100", "105", "107")))

    def test_cutoff_and_limits(self):
        self.reject("TYPE", lambda s: None, cutoff=True)
        self.reject("TYPE", lambda s: None, cutoff="10")
        self.reject("RANGE", lambda s: None, cutoff=-1)
        with self.assertRaises(ReplayInputError):
            replay(confirmed([F1]), 10, max_checkpoint_age=-1)

    def test_input_is_not_modified(self):
        for scenario in (modeled(PRICES), confirmed([F1, P1, P2, dict(P1, qty="2")])):
            frozen = copy.deepcopy(scenario)
            first = replay(scenario, 30)
            self.assertEqual(scenario, frozen)
            second = replay(json.loads(json.dumps(scenario)), 30)
            self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))


SRC_A, SRC_B = "ledger-a", "ledger-b"


def two(fills, checkpoints=(), events=None, sources=(SRC_A, SRC_B)):
    scenario = confirmed(fills, events=events, checkpoints=checkpoints)
    scenario["fill_sources"] = list(sources)
    return scenario


A1 = fill("partial", "A1", 1, "0.5", "110", "0.011", 20, source=SRC_A)
A2 = fill("partial", "A2", 2, "0.5", "120", "0.012", 30, source=SRC_A)
B1 = fill("partial", "B1", 1, "1", "115", "0.023", 25, source=SRC_B)
FA = fill("full", "FA", 1, "2", "120", "0.048", 30, source=SRC_A)


def strip_paths(value):
    """Отчёт без позиционных ссылок на вход: для сравнения при перестановках."""
    if isinstance(value, dict):
        return {k: strip_paths(v) for k, v in value.items() if k not in ("path", "paths", "evidence")}
    if isinstance(value, list):
        return [strip_paths(v) for v in value]
    return value


def lookup(scenario, path):
    name, index = path[:-1].split("[")
    return scenario[name][int(index)]


class Streams(unittest.TestCase):
    """Несколько источников: поток — пара (вариант, источник)."""

    def test_two_sources_add_up_with_own_numbering(self):
        out = replay(two([FA, A1, A2, B1]), 30)
        part = out["variants"]["partial"]
        self.assertEqual((part["outcome"], part["reasons"]), ("known", []))
        # Порядок: время исполнения, затем источник и номер потока.
        self.assertEqual(ids(part), ["confirmed:A1", "confirmed:B1", "confirmed:A2"])
        self.assertEqual([l["remaining_after"] for l in part["remaining"]["ledger"]], ["1.5", "0.5", "0"])
        # 0.5*10 + 1*15 + 0.5*20 - (0.1 + 0.011 + 0.023 + 0.012)
        self.assertEqual(net(part), "29.854")
        self.assertEqual(out["difference"]["partial_minus_full"], "-9.998")
        self.assertEqual(out["fill_contract"], {
            "stream": "variant+source", "sources": "disjoint_additive",
            "declared_sources": [SRC_A, SRC_B]})
        self.assertEqual([(s["source"], s["fills"], s["last_seq"]) for s in part["remaining"]["streams"]],
                         [(SRC_A, 2, 2), (SRC_B, 1, 1)])
        self.assertEqual(reproduce(out), [])

    def test_gap_is_per_stream(self):
        out = replay(two([FA, A2, B1]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual((part["reasons"][0]["source"], part["reasons"][0]["missing_seq"]),
                         (SRC_A, [[1, 1]]))
        self.assertEqual(ids(part), ["confirmed:B1", "confirmed:A2"])
        self.assertEqual((part["remaining"]["qty"], part["remaining"]["status"]), ("0.5", "upper_bound"))
        self.assertEqual(net(out["variants"]["full"]), "39.852")

    def test_checkpoint_of_one_source_says_nothing_about_another(self):
        late = [FA, A1, dict(A2, available_ts=70), B1]
        # Сверка B не обнаруживает недоставленный хвост A.
        out = replay(two(late, [checkpoint("partial", 1, 30, source=SRC_B)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertIsNone(part["remaining"]["complete_through"])
        # С требованием свежести отказ называет источник без сверки.
        out = replay(two(late, [checkpoint("partial", 1, 30, source=SRC_B),
                                checkpoint("full", 1, 30, source=SRC_A),
                                checkpoint("full", 0, 30, source=SRC_B)]), 30, max_checkpoint_age=5)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["COMPLETENESS_STALE"])
        self.assertEqual(part["reasons"][0]["sources"], [{"source": SRC_A, "age": None}])
        self.assertIsNone(net(part))
        self.assertEqual((out["variants"]["full"]["outcome"], net(out["variants"]["full"])),
                         ("known", "39.852"))
        self.assertEqual(out["variants"]["full"]["remaining"]["complete_through"], 30)
        # Сверка самого источника A находит пропуск.
        out = replay(two(late, [checkpoint("partial", 2, 30, source=SRC_A),
                                checkpoint("partial", 1, 30, source=SRC_B)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual(part["reasons"][0]["source"], SRC_A)
        self.assertEqual(part["remaining"]["complete_through"], 30)

    def test_complete_through_is_the_oldest_stream(self):
        points = [checkpoint("partial", 2, 40, source=SRC_A), checkpoint("partial", 1, 33, source=SRC_B)]
        part = replay(two([FA, A1, A2, B1], points), 45, max_checkpoint_age=12)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["complete_through"]), ("known", 33))
        part = replay(two([FA, A1, A2, B1], points), 46, max_checkpoint_age=12)["variants"]["partial"]
        self.assertEqual(codes(part), ["COMPLETENESS_STALE"])
        self.assertEqual(part["reasons"][0]["sources"], [{"source": SRC_B, "age": 13}])

    def test_same_fill_id_from_two_sources_is_a_conflict(self):
        mirror = dict(A1, origin={"source": SRC_B, "record": "row-A1"})
        out = replay(two([FA, A1, mirror]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_CONFLICT"])
        self.assertEqual(part["executions"], [])
        self.assertEqual(part["reasons"][0]["paths"], ["fills[1]", "fills[2]"])

    def test_one_source_record_under_two_ids(self):
        twin = dict(A1, fill_id="A1bis", seq=2)
        out = replay(two([FA, A1, twin]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_CONFLICT"])
        self.assertEqual(part["reasons"][0]["fill_ids"], ["A1", "A1bis"])
        self.assertEqual((part["executions"], part["remaining"]["qty"]), ([], "2"))
        # Та же запись в двух вариантах портит оба.
        cross = dict(A1, fill_id="A1x", variant="full", qty="2")
        out = replay(two([A1, cross]), 30)
        self.assertEqual(codes(out["variants"]["full"]), ["FILL_CONFLICT"])
        self.assertEqual(codes(out["variants"]["partial"]), ["FILL_CONFLICT"])
        # В разных источниках одинаковое имя записи допустимо.
        other = fill("partial", "B9", 1, "1", "115", "0.023", 25, source=SRC_B)
        other["origin"]["record"] = "row-A1"
        self.assertEqual(replay(two([FA, A1, other]), 30)["variants"]["partial"]["outcome"], "known")

    def test_mirrored_execution_is_not_detected_unless_it_overfills(self):
        # Граница контракта: одно исполнение, сообщённое двумя источниками под разными ID.
        mirror = fill("partial", "B1", 1, "0.5", "110", "0.011", 20, source=SRC_B)
        part = replay(two([FA, A1, mirror]), 30)["variants"]["partial"]
        self.assertEqual((part["outcome"], part["remaining"]["qty"]), ("known", "1"))
        self.assertTrue(all(l["data"]["cross_source_tie"] for l in part["remaining"]["ledger"]))
        big = [fill("partial", "A1", 1, "1.5", "110", "0.011", 20, source=SRC_A),
               fill("partial", "B1", 1, "1.5", "110", "0.011", 20, source=SRC_B)]
        part = replay(two([FA] + big), 30)["variants"]["partial"]
        self.assertEqual(codes(part), ["OVERFILL"])

    def test_full_from_two_sources_is_outside_stage1(self):
        halves = [fill("full", "FA", 1, "1", "120", "0.024", 30, source=SRC_A),
                  fill("full", "FB", 1, "1", "120", "0.024", 30, source=SRC_B)]
        full = replay(two(halves), 30)["variants"]["full"]
        self.assertEqual(codes(full), ["STAGE1_FULL_CONTRACT"])
        self.assertEqual((full["remaining"]["qty"], full["remaining"]["status"]), ("0", "confirmed"))

    def test_random_streams_against_a_plain_recount(self):
        """Согласованные потоки двух источников с опозданиями и повторами.

        Независимый пересчёт на Fraction: вариант известен тогда и только
        тогда, когда в каждом потоке видны номера 1..k без пропусков и не
        меньше числа из видимых сверок; тогда остаток и сумма равны прямому
        счёту по различным видимым исполнениям.
        """
        rng = random.Random(1323)
        known = unknown = 0
        for case in range(120):
            side = rng.choice(("long", "short"))
            fills, points, truth = [], [], {}
            left = Fraction(2)
            for source in (SRC_A, SRC_B):
                ts = 0
                rows = []
                for seq in range(1, rng.randint(0, 3) + 1):
                    piece = min(left, Fraction(rng.choice(("0.25", "0.5", "0.75"))))
                    if piece == 0:
                        break
                    left -= piece
                    ts += rng.randint(0, 15)
                    row = fill("partial", "%s-%d" % (source[-1], seq), seq, str(float(piece)),
                               str(rng.randint(80, 125)), "0.0%d" % seq, ts, ts + rng.randint(0, 60),
                               source=source)
                    rows.append(row)
                    fills.append(row)
                    for _ in range(rng.randint(0, 2)):
                        fills.append(dict(row, available_ts=max(
                            ts, row["available_ts"] + rng.randint(-5, 30))))
                truth[source] = rows
                for _ in range(rng.randint(0, 2)):
                    at = rng.randint(0, 70)
                    count = sum(1 for row in rows if row["ts"] < at)
                    points.append(checkpoint("partial", count, at, at + rng.randint(0, 10), source=source))
            rng.shuffle(fills)
            rng.shuffle(points)
            events = [tick(1, str(rng.randint(80, 125)))]
            scenario = two(fills, points, events=events)
            scenario["side"] = side
            for cutoff in (10, 25, 40, 60, 120):
                out = replay(scenario, cutoff)
                part = out["variants"]["partial"]
                complete, total, closed = True, -Fraction("0.1"), Fraction(0)
                sign = 1 if side == "long" else -1
                for source in (SRC_A, SRC_B):
                    seqs = {f["seq"] for f in fills if f["origin"]["source"] == source
                            and f["available_ts"] <= cutoff}
                    need = max([p["count"] for p in points if p["source"] == source
                                and p["available_ts"] <= cutoff] + [max(seqs, default=0)])
                    if seqs != set(range(1, need + 1)):
                        complete = False
                    for row in truth[source]:
                        if row["seq"] in seqs:
                            closed += Fraction(row["qty"])
                            total += sign * Fraction(row["qty"]) * (Fraction(row["price"]) - 100)
                            total -= Fraction(row["fee"])
                self.assertEqual(part["outcome"] == "known", complete, (case, cutoff, part["reasons"]))
                self.assertEqual(Fraction(part["remaining"]["qty"]), 2 - closed)
                if complete:
                    known += 1
                    total += sign * (2 - closed) * (Fraction(events[0]["price"]) - 100)
                    self.assertEqual(Fraction(net(part)), total)
                else:
                    unknown += 1
                    self.assertEqual(set(codes(part)), {"FILL_GAP"})
                    self.assertIsNone(part["stage1"] and net(part))
                self.assertEqual(reproduce(out), [])
        self.assertGreater(known, 300)
        self.assertGreater(unknown, 60)

    def test_sources_declaration(self):
        with self.assertRaises(ReplayInputError) as caught:
            replay(two([FA], sources=(SRC_A, SRC_A)), 30)
        self.assertEqual(caught.exception.code, "SOURCES")
        # Порядок объявления источников на суммы и порядок исполнений не влияет.
        first = replay(two([FA, A1, A2, B1]), 30)
        second = replay(two([B1, A2, FA, A1], sources=(SRC_B, SRC_A)), 30)
        self.assertEqual(ids(first["variants"]["partial"]), ids(second["variants"]["partial"]))
        self.assertEqual(first["difference"], second["difference"])


class CheckpointHistory(unittest.TestCase):
    def part(self, points, cutoff=40, fills=(F1, P1, P2), **options):
        return replay(confirmed(list(fills), checkpoints=points), cutoff, **options)["variants"]["partial"]

    def test_every_checkpoint_is_checked_not_only_the_latest(self):
        # К 25 выдано 0, но P1 исполнен в 20. Последняя сверка сама по себе согласована.
        part = self.part([checkpoint("partial", 0, 25), checkpoint("partial", 2, 30)])
        self.assertEqual(codes(part), ["CHECKPOINT_CONFLICT"])
        self.assertEqual((part["reasons"][0]["fill_id"], part["reasons"][0]["checkpoints"]),
                         ("P1", [[25, 0]]))
        self.assertIsNone(part["remaining"]["complete_through"])
        self.assertEqual(part["remaining"]["status"], "upper_bound")
        # К 15 выдано 1, но P1 исполнен в 20.
        part = self.part([checkpoint("partial", 1, 15), checkpoint("partial", 2, 30)])
        self.assertEqual(codes(part), ["CHECKPOINT_CONFLICT"])

    def test_consistent_history(self):
        points = [checkpoint("partial", 0, 10), checkpoint("partial", 1, 25),
                  checkpoint("partial", 2, 30), checkpoint("partial", 2, 38)]
        part = self.part(points)
        self.assertEqual((part["outcome"], part["remaining"]["complete_through"]), ("known", 38))
        stream = part["remaining"]["streams"][0]
        self.assertEqual((stream["checkpoints"], stream["required_count"]), (4, 2))
        rng = random.Random(3)
        for _ in range(10):
            rng.shuffle(points)
            self.assertEqual(strip_paths(self.part(points)), strip_paths(part))

    def test_count_cannot_decrease(self):
        part = self.part([checkpoint("partial", 2, 30), checkpoint("partial", 1, 35)])
        self.assertEqual(codes(part), ["CHECKPOINT_CONFLICT"])
        self.assertEqual(part["reasons"][0]["checkpoints"], [[30, 2], [35, 1]])

    def test_checkpoint_at_the_time_of_a_fill_may_fall_on_either_side(self):
        # Сверка и P2 в один момент 30: счётчик 1 (до P2) и 2 (после P2) оба согласованы.
        for count in (1, 2):
            part = self.part([checkpoint("partial", count, 30)])
            self.assertEqual((part["outcome"], part["remaining"]["qty"]), ("known", "0"), count)
        # Обе сразу — тоже: между ними исполнение этого же момента.
        part = self.part([checkpoint("partial", 1, 30), checkpoint("partial", 2, 30)])
        self.assertEqual(part["outcome"], "known")
        self.assertEqual(part["remaining"]["streams"][0]["checkpoint"]["count"], 2)
        # Но счётчик 0 в момент 30 противоречит P1, исполненному в 20.
        self.assertEqual(codes(self.part([checkpoint("partial", 0, 30)])), ["CHECKPOINT_CONFLICT"])

    def test_two_counts_at_one_moment_need_the_fill_between_them(self):
        points = [checkpoint("partial", 2, 30), checkpoint("partial", 3, 30)]
        # Третьего отчёта нет: пропуск, а не противоречие.
        part = self.part(points)
        self.assertEqual(codes(part), ["FILL_GAP"])
        self.assertEqual(part["reasons"][0]["missing_seq"], [[3, 3]])
        halves = (F1, P1, fill("partial", "P2", 2, "0.5", "120", "0.012", 30))
        ok = halves + (fill("partial", "P3", 3, "0.5", "121", "0.012", 30),)
        self.assertEqual(self.part(points, fills=ok)["outcome"], "known")
        # Третий отчёт исполнен позже 30: счётчик 3 в момент 30 неверен.
        late = halves + (fill("partial", "P3", 3, "0.5", "121", "0.012", 31),)
        self.assertEqual(codes(self.part(points, fills=late)), ["CHECKPOINT_CONFLICT"])

    def test_repeated_checkpoint_counts_once_with_earliest_availability(self):
        first, again = checkpoint("partial", 2, 30, 30), checkpoint("partial", 2, 30, 40)
        seen = []
        for points in ([first, again], [again, first]):
            scenario = confirmed([F1, P1, P2], checkpoints=points)
            stream = replay(scenario, 40)["variants"]["partial"]["remaining"]["streams"][0]
            point = stream["checkpoint"]
            self.assertEqual((stream["checkpoints"], point["copies"], point["available_ts"]), (1, 2, 30))
            for item in point["evidence"]:
                self.assertEqual(lookup(scenario, item["path"])["available_ts"], item["available_ts"])
            self.assertEqual(point["evidence"][0]["available_ts"], 30)
            seen.append(strip_paths(point))
        self.assertEqual(seen[0], seen[1])
        # На отсечке 35 поздняя копия не видна и в свидетельство не входит.
        point = replay(confirmed([F1, P1, P2], checkpoints=[again, first]), 35)[
            "variants"]["partial"]["remaining"]["streams"][0]["checkpoint"]
        self.assertEqual(point["evidence"], [{"path": "fill_checkpoints[1]", "available_ts": 30}])

    def test_older_checkpoint_delivered_late(self):
        # Старая сверка пришла позже новой: история та же, отказа нет.
        points = [checkpoint("partial", 2, 30, 30), checkpoint("partial", 1, 25, 39)]
        part = self.part(points)
        self.assertEqual((part["outcome"], part["remaining"]["complete_through"]), ("known", 30))
        # Поздно пришедшая старая сверка может и опровергнуть: на отсечке 38 её ещё нет.
        points = [checkpoint("partial", 2, 30, 30), checkpoint("partial", 0, 25, 39)]
        self.assertEqual(self.part(points, cutoff=38)["outcome"], "known")
        self.assertEqual(codes(self.part(points, cutoff=39)), ["CHECKPOINT_CONFLICT"])

    def test_conflict_in_one_stream_keeps_the_other_variant(self):
        out = replay(confirmed([F1, P1, P2], checkpoints=[
            checkpoint("partial", 0, 25), checkpoint("full", 1, 30)]), 40, max_checkpoint_age=10)
        self.assertEqual(codes(out["variants"]["partial"]), ["CHECKPOINT_CONFLICT", "COMPLETENESS_STALE"])
        self.assertEqual((out["variants"]["full"]["outcome"], net(out["variants"]["full"])),
                         ("known", "39.852"))
        self.assertEqual(reproduce(out), [])


class Simultaneous(unittest.TestCase):
    def test_same_moment_in_one_stream_is_ordered_by_seq(self):
        fills = [F1, dict(P1, ts=30, available_ts=30), P2]
        for order in (fills, fills[::-1]):
            part = replay(confirmed(order), 30)["variants"]["partial"]
            self.assertEqual((part["outcome"], ids(part)), ("known", ["confirmed:P1", "confirmed:P2"]))
            self.assertEqual([l["data"]["cross_source_tie"] for l in part["remaining"]["ledger"]],
                             [False, False])

    def test_same_moment_in_two_streams_is_flagged_and_sums_do_not_depend_on_it(self):
        b = fill("partial", "B1", 1, "1", "115", "0.023", 20, source=SRC_B)
        out = replay(two([FA, A1, A2, b]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertEqual([(l["id"], l["data"]["cross_source_tie"]) for l in part["remaining"]["ledger"]],
                         [("confirmed:A1", True), ("confirmed:B1", True), ("confirmed:A2", False)])
        self.assertEqual(net(part), "29.854")
        self.assertEqual(part["remaining"]["qty"], "0")

    def test_time_must_not_decrease_along_the_stream(self):
        out = replay(confirmed([F1, dict(P1, ts=30, available_ts=30), dict(P2, ts=20, available_ts=30)]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(codes(part), ["FILL_ORDER"])
        self.assertEqual(part["reasons"][0]["fill_ids"], ["P1", "P2"])
        # Объёмы однозначны и учтены как верхняя граница остатка; суммы нет.
        self.assertEqual((part["remaining"]["qty"], part["remaining"]["status"]), ("0", "upper_bound"))
        self.assertEqual((part["stage1_passed"], part["stage1"]), (False, None))
        self.assertEqual(net(out["variants"]["full"]), "39.852")
        self.assertEqual(out["difference"]["status"], "unknown")
        self.assertEqual(reproduce(out), [])

    def test_everything_at_the_cutoff_is_visible(self):
        scenario = confirmed([dict(F1, ts=30), P1, P2], checkpoints=[checkpoint("partial", 2, 30)])
        out = replay(scenario, 30, max_mark_age=0)
        self.assertEqual(out["difference"]["status"], "final")
        self.assertEqual(out["mark"]["age"], 0)
        early = replay(scenario, 29)
        self.assertEqual(early["variants"]["partial"]["remaining"]["qty"], "1")
        self.assertEqual(early["as_of"]["visible_checkpoints"], 0)

    def test_fill_later_than_the_last_price_is_valued_by_the_older_price_with_its_age(self):
        fills = [F1, P1]
        out = replay(confirmed(fills, events=[tick(1, "105")]), 30)
        self.assertEqual((out["mark"]["price"], out["mark"]["age"]), ("105", 20))
        self.assertEqual(out["mark"]["used_by"], ["partial"])
        out = replay(confirmed(fills, events=[tick(1, "105")]), 30, max_mark_age=10)
        self.assertEqual((out["mark"]["price"], out["mark"]["reason"]), (None, "STALE"))
        self.assertEqual(out["difference"]["reasons"][0]["code"], "NO_MARK")
        self.assertEqual(net(out["variants"]["full"]), "39.852")


class Evidence(unittest.TestCase):
    """Свидетельство журнала остатка = запись, которая реально была доступна."""

    def check(self, scenario, cutoff):
        out = replay(scenario, cutoff)
        for name in ("full", "partial"):
            running = 0
            for line, execution in zip(out["variants"][name]["remaining"]["ledger"],
                                       out["variants"][name]["executions"]):
                data = line["data"]
                self.assertEqual(data["path"], data["evidence"][0]["path"])
                self.assertEqual(data["available_ts"], data["evidence"][0]["available_ts"])
                self.assertEqual(execution["available_ts"], data["available_ts"])
                self.assertEqual(execution["copies"], len(data["evidence"]))
                times = [item["available_ts"] for item in data["evidence"]]
                self.assertEqual(times, sorted(times))
                for item in data["evidence"]:
                    raw = lookup(scenario, item["path"])
                    self.assertEqual(raw["available_ts"], item["available_ts"])
                    self.assertLessEqual(raw["available_ts"], cutoff)
                    self.assertEqual(raw["fill_id"], execution["fill_id"])
                    self.assertEqual(raw["origin"], data["origin"])
                    self.assertEqual((raw["seq"], raw["ts"]), (data["fill_seq"], data["ts"]))
                    self.assertEqual(Fraction(raw["qty"]), Fraction(line["qty"]))
                running = max(running, data["available_ts"])
                self.assertEqual(line["known_at"], running)
                self.assertLessEqual(line["known_at"], cutoff)
        return out

    def test_late_copy_listed_before_the_early_one(self):
        scenario = confirmed([F1, dict(P1, available_ts=28), P1, P2])
        out = self.check(scenario, 30)
        data = out["variants"]["partial"]["remaining"]["ledger"][0]["data"]
        self.assertEqual((data["path"], data["available_ts"]), ("fills[2]", 20))
        self.assertEqual(data["evidence"], [{"path": "fills[2]", "available_ts": 20},
                                            {"path": "fills[1]", "available_ts": 28}])
        # До 28 поздней копии нет ни в счёте, ни в свидетельстве.
        early = self.check(scenario, 27)
        line = early["variants"]["partial"]["remaining"]["ledger"][0]
        self.assertEqual(line["data"]["evidence"], [{"path": "fills[2]", "available_ts": 20}])
        self.assertEqual(early["variants"]["partial"]["executions"][0]["copies"], 1)

    def test_only_the_late_copy_is_visible_yet(self):
        scenario = confirmed([F1, dict(P1, available_ts=28), dict(P1, available_ts=35), P2])
        out = self.check(scenario, 30)
        data = out["variants"]["partial"]["remaining"]["ledger"][0]["data"]
        self.assertEqual((data["path"], data["available_ts"]), ("fills[1]", 28))

    def test_equal_availability_takes_the_first_in_the_input(self):
        scenario = confirmed([F1, P1, dict(P1), P2])
        data = self.check(scenario, 30)["variants"]["partial"]["remaining"]["ledger"][0]["data"]
        self.assertEqual([item["path"] for item in data["evidence"]], ["fills[1]", "fills[2]"])

    def test_known_at_follows_availability_not_execution_order(self):
        scenario = confirmed([F1, dict(P1, available_ts=70), P2])
        ledger = self.check(scenario, 70)["variants"]["partial"]["remaining"]["ledger"]
        self.assertEqual([(l["id"], l["data"]["available_ts"], l["known_at"]) for l in ledger],
                         [("confirmed:P1", 70, 70), ("confirmed:P2", 30, 70)])

    def test_permutations_and_repeats(self):
        records = [FA, A1, A2, B1, dict(A1, available_ts=26), dict(B1, available_ts=29),
                   dict(A2, qty="0.50", available_ts=33)]
        points = [checkpoint("partial", 2, 30, source=SRC_A), checkpoint("partial", 1, 30, source=SRC_B),
                  checkpoint("partial", 2, 30, 36, source=SRC_A), checkpoint("partial", 1, 22, source=SRC_A)]
        rng = random.Random(29)
        for cutoff in (24, 27, 30, 34, 40):
            base = strip_paths(self.check(two(records, points), cutoff))
            for _ in range(15):
                mixed, mixed_points = records[:], points[:]
                rng.shuffle(mixed)
                rng.shuffle(mixed_points)
                out = self.check(two(mixed, mixed_points), cutoff)
                self.assertEqual(json.dumps(strip_paths(out), sort_keys=True),
                                 json.dumps(base, sort_keys=True))
                self.assertEqual(reproduce(out), [])

    def test_reasons_do_not_depend_on_record_order(self):
        records = [F1, P1, P2, dict(P1, qty="2"), dict(P2, price="-1"),
                   fill("partial", "P7", 3, "1", "120", "0.024", 30, source="somewhere"),
                   dict(P2, fill_id="a b"), fill("partial", "P8", 4, "0.1", "120", "0", 30)]
        base = replay(confirmed(records), 30)
        self.assertEqual(codes(base["variants"]["partial"]),
                         ["FILL_INVALID", "FILL_INVALID", "ORIGIN_UNDECLARED", "FILL_CONFLICT", "FILL_GAP"])
        rng = random.Random(5)
        for _ in range(20):
            mixed = records[:]
            rng.shuffle(mixed)
            out = replay(confirmed(mixed), 30)
            self.assertEqual(json.dumps(strip_paths(out), sort_keys=True),
                             json.dumps(strip_paths(base), sort_keys=True))


class MarkAvailability(unittest.TestCase):
    def test_later_observation_without_usable_price_blocks_the_older_price(self):
        for last in (tick(3, None), [tick(3, "121"), dict(tick(3, "90"), available_ts=30)]):
            events = [tick(1, "105"), tick(2, "111")] + (last if isinstance(last, list) else [last])
            out = replay(confirmed([F1, P1], events=events), 30)
            self.assertEqual(out["mark"]["price"], None)
            self.assertEqual(out["mark"]["reason"], "LATER_OBSERVATION_UNUSABLE")
            self.assertEqual((out["mark"]["source"]["seq"], out["mark"]["blocked_by_seq"]), (2, 3))
            self.assertEqual(out["mark"]["used_by"], [])
            part = out["variants"]["partial"]
            self.assertEqual((part["outcome"], part["stage1"]["status"], net(part)),
                             ("known", "unknown", None))
            self.assertEqual(net(out["variants"]["full"]), "39.852")
            self.assertEqual(out["difference"]["status"], "unknown")
            self.assertEqual(out["difference"]["reasons"][0]["detail"], "LATER_OBSERVATION_UNUSABLE")
            self.assertEqual(reproduce(out), [])
            # До появления третьего наблюдения цена 111 применима.
            self.assertEqual(replay(confirmed([F1, P1], events=events), 29)["mark"]["price"], "111")

    def test_a_later_priced_observation_restores_the_mark(self):
        events = [tick(1, "105"), tick(2, None), tick(4, "121")]
        out = replay(confirmed([F1, P1], events=events), 40)
        self.assertEqual((out["mark"]["price"], out["mark"]["blocked_by_seq"]), ("121", None))
        self.assertEqual(len(out["as_of"]["missing"]), 2)
        self.assertEqual(out["difference"]["status"], "estimate")
        self.assertTrue(out["difference"]["mark_used"])


class ReportFields(unittest.TestCase):
    """Показанные поля равны фактическим аргументам и выводам этапа 1."""

    def test_calls_store_the_exact_arguments(self):
        seen = []

        def spy(side, qty, entry, entry_fee, full, partial, mark=None):
            seen.append(json.loads(json.dumps(
                {"side": side, "qty": qty, "entry": entry, "entry_fee": entry_fee,
                 "full": full, "partial": partial, "mark": mark})))
            return compare(side, qty, entry, entry_fee, full, partial, mark)

        for scenario, cutoff in Stage1Reproduction.CASES:
            del seen[:]
            out = replay(scenario, cutoff, compare=spy)
            self.assertEqual([call["args"] for call in out["stage1_calls"]], seen)
            self.assertEqual(reproduce(out), [])

    def test_mark_shown_and_mark_used(self):
        done = replay(confirmed([F1, P1, P2]), 30)
        self.assertEqual(done["mark"]["price"], "121")
        self.assertEqual(done["mark"]["used_by"], [])
        self.assertFalse(done["difference"]["mark_used"])
        for name in ("full", "partial"):
            self.assertEqual(done["variants"][name]["stage1_mark"], "121")     # передана
            self.assertFalse(done["variants"][name]["stage1_mark_used"])       # но не применена
        mixed = replay(confirmed([F1, P1]), 30)
        self.assertEqual(mixed["mark"]["used_by"], ["partial"])
        self.assertTrue(mixed["difference"]["mark_used"])
        self.assertEqual(mixed["difference"]["status"], "estimate")
        self.assertFalse(mixed["variants"]["full"]["stage1_mark_used"])
        self.assertTrue(mixed["variants"]["partial"]["stage1_mark_used"])

    def test_scope_of_the_stage1_report(self):
        out = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        self.assertEqual(out["variants"]["full"]["stage1_scope"], "all_executions")
        part = out["variants"]["partial"]
        self.assertEqual(part["stage1_scope"], "undisputed_only")
        self.assertEqual(part["stage1"]["remaining_qty"], part["remaining"]["qty"])
        self.assertEqual(part["remaining"]["status"], "upper_bound")
        blocked = replay(confirmed([F1, P1, P2, fill("partial", "P3", 3, "1", "125", "0.01", 30)]), 30)
        part = blocked["variants"]["partial"]
        self.assertEqual((part["stage1_scope"], part["stage1_mark"], part["stage1_mark_used"],
                          part["stage1_call"]), (None, None, False, None))
        # Исполнения показаны, но в этап 1 не переданы: в аргументах пустая заглушка.
        self.assertEqual(len(part["executions"]), 3)
        self.assertEqual(blocked["stage1_calls"][0]["placeholders"], ["partial"])

    def test_field_tampering_is_detected(self):
        mutations = {
            "executions vs args": lambda r: r["variants"]["partial"]["executions"][0].update(qty="1.5"),
            "remaining vs stage1": lambda r: r["variants"]["partial"]["remaining"].update(qty="0.5"),
            "ledger vs executions": lambda r: r["variants"]["partial"]["remaining"]["ledger"].pop(),
            "ledger tail": lambda r: r["variants"]["partial"]["remaining"]["ledger"][-1].update(
                remaining_after="0.25"),
            "mark used flag": lambda r: r["variants"]["partial"].update(stage1_mark_used=False),
            "mark used_by": lambda r: r["mark"].update(used_by=["full", "partial"]),
            "shown mark": lambda r: r["mark"].update(price="1"),
            "difference flag": lambda r: r["difference"].update(mark_used=False),
            "scope": lambda r: r["variants"]["full"].update(stage1_scope="undisputed_only"),
            "reads": lambda r: r["stage1_calls"][0].update(reads=["full"]),
            "placeholder": lambda r: r["stage1_calls"][0].update(placeholders=["partial"]),
            "passed flag": lambda r: r["variants"]["full"].update(stage1_passed=False),
            "reason on known": lambda r: r["variants"]["full"]["reasons"].append({"code": "FILL_GAP"}),
        }
        good = replay(confirmed([F1, P1]), 30)
        self.assertEqual(reproduce(good), [])
        for label, mutate in mutations.items():
            bad = copy.deepcopy(good)
            mutate(bad)
            self.assertNotEqual(reproduce(bad), [], label)
        second = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        bad = copy.deepcopy(second)
        bad["stage1_calls"][1]["args"]["qty"] = "3"
        self.assertNotEqual(reproduce(bad), [])

    def test_result_is_json_and_does_not_share_objects_with_calls(self):
        out = replay(confirmed([F1, P1]), 30)
        out["stage1_calls"][0]["args"]["partial"][0]["qty"] = "9"
        self.assertEqual(out["variants"]["partial"]["executions"][0]["qty"], "1")
        self.assertEqual(json.loads(json.dumps(replay(confirmed([F1, P1]), 30)))["schema"], RESULT_SCHEMA)
        # Аргументы разных вызовов не делят объекты между собой.
        two_calls = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        first, second = two_calls["stage1_calls"]
        self.assertEqual((first["args"]["mark"], second["args"]["mark"]), ("121", None))
        first["args"]["partial"][0]["qty"] = "9"
        first["args"]["full"].append("x")
        self.assertEqual(second["args"]["partial"][0]["qty"], "1")
        self.assertEqual(len(second["args"]["full"]), 1)
        self.assertEqual(two_calls["variants"]["full"]["executions"][0]["qty"], "2")


if __name__ == "__main__":
    unittest.main()
```

## probe_v2.py

Входы, на которых я ожидала несогласованность. Запускается на версии №1321.

```python
"""Проверка прототипа №1321 (v2) на входах, где ожидалась несогласованность."""
import sys
sys.path.insert(0, sys.argv[1])
from replay import replay, SCHEMA

def tick(seq, price):
    return {"seq": seq, "ts": seq * 10, "available_ts": seq * 10, "type": "tick", "price": price}
def fill(variant, fid, seq, qty, price, fee, ts, available=None, source="A"):
    return {"variant": variant, "fill_id": fid, "seq": seq,
            "origin": {"source": source, "record": "row-" + fid},
            "qty": qty, "price": price, "fee": fee, "ts": ts,
            "available_ts": ts if available is None else available}
def cp(variant, count, ts, available=None, source="A"):
    return {"variant": variant, "source": source, "count": count, "ts": ts,
            "available_ts": ts if available is None else available}
def sc(fills, cps=(), sources=("A",), events=None):
    return {"schema": SCHEMA, "fill_mode": "confirmed", "run_id": "probe", "side": "long",
            "qty": "2", "entry": "100", "entry_fee": "0.1",
            "events": [tick(1, "105"), tick(2, "111"), tick(3, "121")] if events is None else events,
            "fill_sources": list(sources), "fills": list(fills), "fill_checkpoints": list(cps)}
F1 = fill("full", "F1", 1, "2", "120", "0.048", 30)
P1 = fill("partial", "P1", 1, "1", "110", "0.022", 20)
P2 = fill("partial", "P2", 2, "1", "120", "0.024", 30)
def part(out): return out["variants"]["partial"]
def codes(v): return [r["code"] for r in v["reasons"]]

# 1. Свидетельство журнала: поздняя копия стоит в списке раньше ранней.
out = replay(sc([F1, dict(P1, available_ts=28), P1, P2]), 30)
d = part(out)["remaining"]["ledger"][0]["data"]
print("1 ledger evidence:", d["path"], "available_ts", d["available_ts"],
      "| запись по этому пути доступна с 28")
out2 = replay(sc([F1, P1, dict(P1, available_ts=28), P2]), 30)
print("1 after swap:", part(out2)["remaining"]["ledger"][0]["data"]["path"])

# 2. Два источника, у каждого своя нумерация с 1.
A1 = fill("partial", "A1", 1, "1", "110", "0.022", 20, source="A")
B1 = fill("partial", "B1", 1, "1", "120", "0.024", 30, source="B")
out = replay(sc([F1, A1, B1], sources=("A", "B")), 30)
print("2 two sources own numbering:", part(out)["outcome"], codes(part(out)),
      [e["id"] for e in part(out)["executions"]])

# 3. Сверка источника B закрывает полноту чужого потока A.
A2 = fill("partial", "A2", 2, "1", "120", "0.024", 30, available=70, source="A")
out = replay(sc([F1, A1, A2], cps=[cp("partial", 1, 30, source="B")], sources=("A", "B")), 30,
             max_checkpoint_age=5)
print("3 foreign checkpoint:", part(out)["outcome"], codes(part(out)),
      part(out)["remaining"]["complete_through"])

# 4. История сверок: ранняя сверка противоречит исполнению, проверяется только последняя.
out = replay(sc([F1, P1, P2], cps=[cp("partial", 0, 25), cp("partial", 2, 30)]), 30)
print("4 early checkpoint contradiction:", part(out)["outcome"], codes(part(out)))

# 5. Повтор одной и той же сверки с разным временем доставки и перестановка.
a, b = cp("partial", 2, 30, available=30), cp("partial", 2, 30, available=40)
x = part(replay(sc([F1, P1, P2], cps=[a, b]), 40))["remaining"]["complete_through"]
y = part(replay(sc([F1, P1, P2], cps=[b, a]), 40))["remaining"]["complete_through"]
print("5 repeated checkpoint available_ts:", x["available_ts"], "vs", y["available_ts"])

# 6. Порядок причин зависит от порядка записей.
bad = fill("partial", "P9", 3, "1", "120", "0.024", 30, source="Z")
dup = dict(P1, qty="2")
x = codes(part(replay(sc([F1, P1, P2, bad, dup]), 30)))
y = codes(part(replay(sc([F1, dup, bad, P2, P1]), 30)))
print("6 reasons order:", x, "vs", y)

# 7. Одна запись источника под двумя ID.
twin = dict(P1, fill_id="P1bis", seq=2)
out = replay(sc([F1, P1, twin]), 30)
print("7 one record two ids:", part(out)["outcome"], part(out)["remaining"]["qty"])

# 8. Время исполнения убывает с номером.
out = replay(sc([F1, dict(P1, ts=30, available_ts=30), dict(P2, ts=20, available_ts=30)]), 30)
print("8 ts decreasing with seq:", part(out)["outcome"], codes(part(out)))

# 9. Позже последней цены есть наблюдение без цены.
ev = [tick(1, "105"), tick(2, "111"), {"seq": 3, "ts": 30, "available_ts": 30, "type": "tick", "price": None}]
out = replay(sc([F1, P1], events=ev), 30)
print("9 mark with later unpriced observation:", out["mark"]["price"], out["difference"]["status"],
      out["difference"]["partial_minus_full"])

# 10. Этап 1: поле stage1_input и вызовы.
out = replay(sc([F1, P1, P2, fill("partial", "P3", 3, "1", "125", "0.01", 30)]), 30)
print("10 overfill placeholder:", out["stage1_input"]["partial"], out["stage1_calls"])
out = replay(sc([F1, P1, P2]), 30)
print("10 final shows mark:", out["variants"]["full"]["stage1"]["status"], out["variants"]["full"]["stage1_mark"])
```

## probe_v3.py

Те же входы на новой версии. Отличается только чтением полей результата.

```python
"""Те же входы на новой версии (v3)."""
import sys
sys.path.insert(0, sys.argv[1])
from replay import replay, SCHEMA

def tick(seq, price):
    return {"seq": seq, "ts": seq * 10, "available_ts": seq * 10, "type": "tick", "price": price}
def fill(variant, fid, seq, qty, price, fee, ts, available=None, source="A"):
    return {"variant": variant, "fill_id": fid, "seq": seq,
            "origin": {"source": source, "record": "row-" + fid},
            "qty": qty, "price": price, "fee": fee, "ts": ts,
            "available_ts": ts if available is None else available}
def cp(variant, count, ts, available=None, source="A"):
    return {"variant": variant, "source": source, "count": count, "ts": ts,
            "available_ts": ts if available is None else available}
def sc(fills, cps=(), sources=("A",), events=None):
    return {"schema": SCHEMA, "fill_mode": "confirmed", "run_id": "probe", "side": "long",
            "qty": "2", "entry": "100", "entry_fee": "0.1",
            "events": [tick(1, "105"), tick(2, "111"), tick(3, "121")] if events is None else events,
            "fill_sources": list(sources), "fills": list(fills), "fill_checkpoints": list(cps)}
F1 = fill("full", "F1", 1, "2", "120", "0.048", 30)
P1 = fill("partial", "P1", 1, "1", "110", "0.022", 20)
P2 = fill("partial", "P2", 2, "1", "120", "0.024", 30)
def part(out): return out["variants"]["partial"]
def codes(v): return [r["code"] for r in v["reasons"]]

# 1. Свидетельство журнала: поздняя копия стоит в списке раньше ранней.
out = replay(sc([F1, dict(P1, available_ts=28), P1, P2]), 30)
d = part(out)["remaining"]["ledger"][0]["data"]
print("1 ledger evidence:", d["path"], "available_ts", d["available_ts"], d["evidence"])
out2 = replay(sc([F1, P1, dict(P1, available_ts=28), P2]), 30)
print("1 after swap:", part(out2)["remaining"]["ledger"][0]["data"]["path"])

# 2. Два источника, у каждого своя нумерация с 1.
A1 = fill("partial", "A1", 1, "1", "110", "0.022", 20, source="A")
B1 = fill("partial", "B1", 1, "1", "120", "0.024", 30, source="B")
out = replay(sc([F1, A1, B1], sources=("A", "B")), 30)
print("2 two sources own numbering:", part(out)["outcome"], codes(part(out)),
      [e["id"] for e in part(out)["executions"]])

# 3. Сверка источника B закрывает полноту чужого потока A.
A2 = fill("partial", "A2", 2, "1", "120", "0.024", 30, available=70, source="A")
out = replay(sc([F1, A1, A2], cps=[cp("partial", 1, 30, source="B")], sources=("A", "B")), 30,
             max_checkpoint_age=5)
print("3 foreign checkpoint:", part(out)["outcome"], codes(part(out)),
      part(out)["remaining"]["complete_through"],
      [r.get("sources") for r in part(out)["reasons"]])

# 4. История сверок: ранняя сверка противоречит исполнению, проверяется только последняя.
out = replay(sc([F1, P1, P2], cps=[cp("partial", 0, 25), cp("partial", 2, 30)]), 30)
print("4 early checkpoint contradiction:", part(out)["outcome"], codes(part(out)))

# 5. Повтор одной и той же сверки с разным временем доставки и перестановка.
a, b = cp("partial", 2, 30, available=30), cp("partial", 2, 30, available=40)
x = part(replay(sc([F1, P1, P2], cps=[a, b]), 40))["remaining"]["streams"][0]["checkpoint"]
y = part(replay(sc([F1, P1, P2], cps=[b, a]), 40))["remaining"]["streams"][0]["checkpoint"]
print("5 repeated checkpoint available_ts:", x["available_ts"], "vs", y["available_ts"])

# 6. Порядок причин зависит от порядка записей.
bad = fill("partial", "P9", 3, "1", "120", "0.024", 30, source="Z")
dup = dict(P1, qty="2")
x = codes(part(replay(sc([F1, P1, P2, bad, dup]), 30)))
y = codes(part(replay(sc([F1, dup, bad, P2, P1]), 30)))
print("6 reasons order:", x, "vs", y)

# 7. Одна запись источника под двумя ID.
twin = dict(P1, fill_id="P1bis", seq=2)
out = replay(sc([F1, P1, twin]), 30)
print("7 one record two ids:", part(out)["outcome"], codes(part(out)), part(out)["remaining"]["qty"])

# 8. Время исполнения убывает с номером.
out = replay(sc([F1, dict(P1, ts=30, available_ts=30), dict(P2, ts=20, available_ts=30)]), 30)
print("8 ts decreasing with seq:", part(out)["outcome"], codes(part(out)))

# 9. Позже последней цены есть наблюдение без цены.
ev = [tick(1, "105"), tick(2, "111"), {"seq": 3, "ts": 30, "available_ts": 30, "type": "tick", "price": None}]
out = replay(sc([F1, P1], events=ev), 30)
print("9 mark with later unpriced observation:", out["mark"]["price"], out["mark"]["reason"],
      out["difference"]["status"], out["difference"]["partial_minus_full"],
      "| full", out["variants"]["full"]["stage1"]["total_net"])

# 10. Этап 1: поле stage1_input и вызовы.
out = replay(sc([F1, P1, P2, fill("partial", "P3", 3, "1", "125", "0.01", 30)]), 30)
c = out["stage1_calls"][0]
print("10 overfill placeholder:", c["args"]["partial"], "reads", c["reads"], "placeholders", c["placeholders"])
out = replay(sc([F1, P1, P2]), 30)
print("10 final shows mark:", out["variants"]["full"]["stage1"]["status"], out["variants"]["full"]["stage1_mark"],
      "used", out["variants"]["full"]["stage1_mark_used"], "mark.used_by", out["mark"]["used_by"])
```

## regress_v2.py

```python
"""Сверка с прототипом №1321 (v2) на случайных входах. Запуск: regress_v2.py <каталог v2> <каталог v3>."""
import collections
import copy
import importlib.util
import random
import sys


def load(folder, name):
    spec = importlib.util.spec_from_file_location(name, folder + "/replay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, sys.argv[2])          # exit_compare.py один и тот же в обоих каталогах
old, new = load(sys.argv[1], "replay_v2"), load(sys.argv[2], "replay_v3")
SOURCE = "synthetic-ledger"


def tick(seq, price, available=None):
    return {"seq": seq, "ts": seq * 10, "available_ts": seq * 10 if available is None else available,
            "type": "tick", "price": price}


def bar(seq, low, high, close):
    return {"seq": seq, "ts": seq * 10, "available_ts": seq * 10, "type": "bar",
            "low": low, "high": high, "close": close}


def view(out):
    """Общая часть отчётов двух версий."""
    seen = {}
    for name in ("full", "partial"):
        report = out["variants"][name]
        seen[name] = (report["outcome"], sorted(r["code"] for r in report["reasons"]),
                      report["stage1"], report["stage1_mark"],
                      sorted(e["id"] for e in report["executions"]),
                      report["remaining"]["qty"], report["remaining"]["status"])
    seen["difference"] = (out["difference"]["status"], out["difference"]["partial_minus_full"])
    seen["mark"] = out["mark"]["price"]
    return seen


def without_mark(seen):
    """То же без цены переоценки и без переданного в этап 1 значения mark."""
    out = {name: seen[name][:3] + seen[name][4:] for name in ("full", "partial")}
    out["difference"] = seen["difference"]
    return out


def both(scenario, cutoff, **options):
    first = old.replay(dict(copy.deepcopy(scenario), schema=old.SCHEMA), cutoff, **options)
    second = new.replay(dict(copy.deepcopy(scenario), schema=new.SCHEMA), cutoff, **options)
    return view(first), view(second), second


# ---- modeled: логика не менялась, отчёты должны совпасть полностью
rng = random.Random(5)
same = withheld = total = 0
for case in range(400):
    events = []
    for seq in range(1, rng.randint(2, 9)):
        roll = rng.random()
        if roll < 0.1:
            events.append(tick(seq, None))
        elif roll < 0.55:
            events.append(tick(seq, str(rng.randint(84, 126)), seq * 10 + rng.choice((0, 0, 0, 25))))
        else:
            low, close, high = sorted(rng.randint(84, 126) for _ in range(3))
            events.append(bar(seq, str(low), str(high), str(close)))
    side = rng.choice(("long", "short"))
    up = side == "long"
    order = lambda i, k, q, p: {"order_id": i, "kind": k, "priority": 0, "qty": q, "price": p}
    scenario = {
        "fill_mode": "modeled", "run_id": "syn", "side": side, "qty": "2", "entry": "100",
        "entry_fee": "0.1", "fee_rates": {"target": "0.0002", "stop": "0.0005"}, "events": events,
        "plans": {"full": [order("FT", "target", "2", "120" if up else "80"),
                           order("FS", "stop", "2", "90" if up else "110")],
                  "partial": [order("PT1", "target", "1", "110" if up else "90"),
                              order("PT2", "target", "1", "120" if up else "80"),
                              order("PS", "stop", "2", "90" if up else "110")]}}
    for cutoff in (5, 25, 45, 65, 100):
        a, b, _ = both(scenario, cutoff)
        total += 1
        same += a == b
        # Единственное ожидаемое отличие: цена после более позднего наблюдения без цены
        # не показывается и не передаётся; исходы, исполнения, суммы и разность те же.
        withheld += a != b and b["mark"] is None and without_mark(a) == without_mark(b)
print("modeled: совпало полностью", same, "+ отличается только снятой ценой", withheld, "из", total)

# ---- confirmed, один источник
rng = random.Random(20261229)
kinds = collections.Counter()
unexplained = []
for case in range(600):
    fills, points = [], []
    for name, size in (("full", 1), ("partial", 3)):
        ts = 0
        for seq in range(1, rng.randint(0, size) + 1):
            ts = rng.randint(1, 60) if rng.random() < 0.15 else ts + rng.randint(0, 20)
            record = {"variant": name, "fill_id": "%s%d" % (name[0].upper(), seq), "seq": seq,
                      "origin": {"source": SOURCE, "record": "row-%s%d" % (name, seq)},
                      "qty": rng.choice(("0.5", "1", "2")), "price": str(rng.randint(80, 125)),
                      "fee": "0.01", "ts": ts, "available_ts": ts + rng.randint(0, 40)}
            fills.append(record)
            if rng.random() < 0.3:
                fills.append(dict(record, available_ts=record["available_ts"] + rng.randint(0, 9),
                                  qty=rng.choice((record["qty"], record["qty"], "0.25"))))
        for _ in range(rng.choice((0, 0, 1, 1, 2))):
            ts = rng.randint(1, 70)
            points.append({"variant": name, "source": SOURCE, "count": rng.randint(0, 3), "ts": ts,
                           "available_ts": ts + rng.randint(0, 20)})
    events = [tick(seq, rng.choice((None, "95", "105", "115")) if seq == 4 else str(rng.randint(80, 125)))
              for seq in range(1, rng.randint(2, 6))]
    rng.shuffle(fills)
    scenario = {"fill_mode": "confirmed", "run_id": "syn", "side": rng.choice(("long", "short")),
                "qty": "2", "entry": "100", "entry_fee": "0.1", "events": events,
                "fill_sources": [SOURCE], "fills": fills, "fill_checkpoints": points}
    for cutoff in (15, 30, 45, 60, 100):
        a, b, full = both(scenario, cutoff)
        if a == b:
            kinds["совпало полностью"] += 1
            continue
        why = set()
        for name in ("full", "partial"):
            if a[name] == b[name]:
                continue
            added = set(b[name][1]) - set(a[name][1])
            dropped = set(a[name][1]) - set(b[name][1])
            if "FILL_ORDER" in added:
                why.add("v3: время убывает с номером потока (FILL_ORDER)")
            elif "CHECKPOINT_CONFLICT" in added:
                why.add("v3: противоречие с ранней сверкой истории")
            elif dropped == {"CHECKPOINT_CONFLICT"} and added <= {"FILL_GAP"}:
                why.add("v3: два счётчика одного момента — не противоречие")
            elif a[name][:2] == b[name][:2] and a["mark"] != b["mark"] and b["mark"] is None:
                why.add("v3: цена не применяется после наблюдения без цены")
            else:
                why.add("НЕ ОБЪЯСНЕНО")
                unexplained.append((case, cutoff, name, a[name], b[name]))
        if not why:
            if a["mark"] != b["mark"] and b["mark"] is None:
                why.add("v3: цена не применяется после наблюдения без цены")
            else:
                why.add("НЕ ОБЪЯСНЕНО")
                unexplained.append((case, cutoff, "difference", a, b))
        for item in why:
            kinds[item] += 1
print("confirmed, 3000 прогонов:")
for item, count in kinds.most_common():
    print("  %5d  %s" % (count, item))
print("не объяснено:", len(unexplained))
for item in unexplained[:5]:
    print("   ", item)
```

## Запуск и фактические результаты

Временная копия вне репозитория. В каталоге `v3` три файла: `replay.py`, `test_replay.py` и `exit_compare.py` без изменений из ревизии `49200108…`. В каталоге `v2` — два блока из №1321 и тот же `exit_compare.py`. sha256: `replay.py` `29cc3343a3022da6235bb2175ec4475c60c808f4d4214d5f793103c550572e4e`, `test_replay.py` `4eece78936c1ee7fc82f4d0bd209fe8713d576a0b3662c889ec0016b42fb16da`, `probe_v2.py` `d2b26c9a19abfecafadac4e0c844ab011ed0880f70605b4aa437d160da534b6a`, `probe_v3.py` `0c8bbd4963bbb8fdabbdbb7d1d2a0c6e9f23d91eafa08b1453ab30d30b067f2e`, `regress_v2.py` `32250ed0ac9bfc0b731febf8a7428a252aa26e5eaa59ed95fdb9f0179f8b0f27`. Блоки выше собраны из этих файлов программно.

```text
$ python3.12 --version
Python 3.12.3
$ cd v3 && python3.12 -m unittest test_replay
.......................................................................................
----------------------------------------------------------------------
Ran 87 tests in 1.190s

OK
```

То же на Python 3.13.18: `OK`, 87 тестов.

| Класс | Тестов | Что проверяет |
|---|---|---|
| Modes | 3 | регрессия этапа 2: режимы обязательны и не смешиваются |
| ConfirmedFills | 18 | регрессия этапа 2 в новой форме отчёта: итог, оценка, шорт, поздняя доставка, возраст сверки, повторы, конфликты, превышение, граница full, невидимые записи |
| ModeledFills | 9 | регрессия этапа 2: цель, стоп, касание, цель со стопом в одном баре, пропуски, повторы наблюдений |
| EqualPriority | 7 | регрессия этапа 2: равный приоритет |
| Precision | 4 | регрессия этапов 1 и 2: 40 знаков против `Fraction`, три внешних контекста Decimal |
| Stage1Reproduction | 4 | повтор этапа 1 по отчёту после JSON на 11 сценариях; 200 случайных входов этапа 1 через confirmed дают тот же ответ, что прямой вызов `compare` |
| NoFuture | 2 | 150 потоков confirmed на 6 отсечках (теперь с историей из двух сверок) и 300 потоков modeled: результат равен результату без скрытых записей |
| Rejection | 4 | общие отказы ввода, вход не изменяется |
| Streams | 10 | два источника со своей нумерацией; пропуск по потоку; сверка одного источника не закрывает другой; `complete_through` по самому старому потоку; один ID из двух источников; одна запись под двумя ID; зеркальное исполнение; full из двух источников; объявление источников; 600 прогонов против независимого пересчёта на `Fraction` |
| CheckpointHistory | 8 | проверяется каждая сверка истории; согласованная история при перестановках; убывание счётчика; сверка в момент исполнения по обе стороны; два счётчика одного момента; повтор сверки; поздно доставленная старая сверка; отказ одного потока не трогает другой вариант |
| Simultaneous | 5 | один момент в одном потоке; один момент в двух потоках; убывание времени по номеру; всё на отсечке видно; исполнение позже последней цены |
| Evidence | 6 | путь и время свидетельства от одной записи; поздняя копия раньше ранней; видна только поздняя копия; равная доступность; `known_at`; 75 перестановок с повторами на 5 отсечках; порядок причин |
| MarkAvailability | 2 | позднее наблюдение без цены блокирует старую цену; новое наблюдение её возвращает |
| ReportFields | 5 | аргументы в отчёте равны перехваченным фактическим; передана и применена цена; область отчёта этапа 1; 14 видов порчи полей обнаруживаются; объекты не разделяются |

### Те же входы до и после

```text
$ python3.12 probe_v2.py v2
1 ledger evidence: fills[1] available_ts 20 | запись по этому пути доступна с 28
1 after swap: fills[1]
2 two sources own numbering: unknown ['FILL_CONFLICT'] []
3 foreign checkpoint: known [] {'ts': 30, 'count': 1, 'source': 'B', 'available_ts': 30}
4 early checkpoint contradiction: known []
5 repeated checkpoint available_ts: 40 vs 30
6 reasons order: ['ORIGIN_UNDECLARED', 'FILL_CONFLICT'] vs ['ORIGIN_UNDECLARED', 'FILL_CONFLICT']
7 one record two ids: known 0
8 ts decreasing with seq: known []
9 mark with later unpriced observation: 111 estimate -18.974
10 overfill placeholder: [] [{'mark': '121', 'variants': ['full'], 'difference': False}]
10 final shows mark: final 121
$ python3.12 probe_v3.py v3
1 ledger evidence: fills[2] available_ts 20 [{'path': 'fills[2]', 'available_ts': 20}, {'path': 'fills[1]', 'available_ts': 28}]
1 after swap: fills[1]
2 two sources own numbering: known [] ['confirmed:A1', 'confirmed:B1']
3 foreign checkpoint: unknown ['FILL_GAP', 'COMPLETENESS_STALE'] None [None, [{'source': 'A', 'age': None}]]
4 early checkpoint contradiction: unknown ['CHECKPOINT_CONFLICT']
5 repeated checkpoint available_ts: 30 vs 30
6 reasons order: ['ORIGIN_UNDECLARED', 'FILL_CONFLICT'] vs ['ORIGIN_UNDECLARED', 'FILL_CONFLICT']
7 one record two ids: unknown ['FILL_CONFLICT'] 2
8 ts decreasing with seq: unknown ['FILL_ORDER']
9 mark with later unpriced observation: None LATER_OBSERVATION_UNUSABLE unknown None | full 39.852
10 overfill placeholder: [] reads ['full'] placeholders ['partial']
10 final shows mark: final 121 used False mark.used_by []
```

В строке 1 после перестановки путь `fills[1]` в обеих версиях: там теперь лежит ранняя копия. В №1321 путь не менялся при перестановке, в новой версии он следует за ранней копией. В строке 3 новой версии `FILL_GAP` относится к потоку B, `COMPLETENESS_STALE` — к источнику A.

### Регрессии этапов 1 и 2

Этап 1: `exit_compare.py` не менялся (sha256 тот же). Тест `test_confirmed_mode_equals_direct_stage1` сравнивает 200 случайных входов с прямым вызовом `compare`. Тесты этапа 1 из `tools/enot_twins/` я не открывала и не запускала.

Этап 2: все 51 тест №1321 перенесены. Изменены только обращения к новой форме отчёта и один случай: две сверки одного момента с разными счётчиками переехали из `test_checkpoint_conflicts` в `CheckpointHistory`, где дают `FILL_GAP`. Сама версия №1321 на своих тестах: `Ran 51 tests ... OK`.

```text
$ python3.12 regress_v2.py v2 v3
modeled: совпало полностью 1854 + отличается только снятой ценой 146 из 2000
confirmed, 3000 прогонов:
   2774  совпало полностью
    138  v3: цена не применяется после наблюдения без цены
     60  v3: противоречие с ранней сверкой истории
     23  v3: время убывает с номером потока (FILL_ORDER)
      9  v3: два счётчика одного момента — не противоречие
не объяснено: 0
```

Сравнивались исход, коды причин, отчёт этапа 1, переданная цена, ID исполнений, остаток и его статус, разность и цена переоценки. В `modeled` 400 потоков на 5 отсечках: исходы, исполнения, суммы и разность совпали во всех 2000 прогонах; в 146 отличается только цена переоценки, которую новая версия не показывает и не передаёт после более позднего наблюдения без цены. В `confirmed` с одним источником 600 сценариев на 5 отсечках: 2774 совпали полностью, остальные 226 прогонов (230 отметок, прогон может попасть в две категории) объясняются четырьмя намеренными изменениями контракта, необъяснённых нет.

### Ход проверки

Первый прогон перенесённых тестов: 2 падения из 51, оба в моих ожиданиях. В `modeled` при неоднозначности пустой список бесспорных исполнений передаётся в этап 1 по-настоящему, а я ждала заглушку. После добавления новых классов: одна ошибка в коде — `reproduce` падала исключением на испорченном отчёте, который этап 1 отклоняет; теперь это расхождение в списке. В случайном тесте потоков ожидание числа отказов было завышено, логика с пересчётом совпала с первого запуска. Сравнение с №1321 сначала показало 82 отличия в `modeled`; все оказались снятой ценой у закрытых вариантов, сравнение уточнено.

### Проверка тестов порчей кода

Двадцать семь временных правок по одной, в отдельной копии. Первый прогон: 26 пойманы, одна выжила (аргументы разных вызовов делили один список). Добавлена проверка в `test_result_is_json_and_does_not_share_objects_with_calls`, после этого пойманы все.

| Правка | Результат |
|---|---|
| свидетельство: путь первой копии списка, время минимальное | FAILED (failures=2) |
| свидетельство: копии не сортируются по доступности | FAILED (failures=3) |
| known_at строки журнала = время доступности самой строки | FAILED (failures=1) |
| номера seq общие для всех источников варианта | FAILED (failures=3) |
| сверка одного источника действует на все потоки варианта | FAILED (failures=3) |
| свежесть сверки: достаточно одного источника | FAILED (failures=2) |
| проверяется только последняя сверка истории | FAILED (failures=2) |
| убывание счётчика сверок не проверяется | FAILED (failures=1) |
| исполнение в момент сверки обязано быть внутри счётчика | FAILED (failures=3) |
| требуемое число отчётов берётся из последней сверки, а не из наибольшей | FAILED (failures=3) |
| повтор сверки: время доступности последней копии | FAILED (failures=1) |
| убывание времени по номеру потока не проверяется | FAILED (failures=1) |
| одна запись источника под двумя ID учитывается дважды | FAILED (failures=1) |
| порядок причин зависит от порядка записей | FAILED (failures=1) |
| общий порядок варианта: по источнику, а не по времени | FAILED (failures=3) |
| совпадение времени в разных источниках не отмечается | FAILED (failures=2) |
| дважды объявленный источник принимается | FAILED (failures=1) |
| цена применяется после более позднего наблюдения без цены | FAILED (failures=1) |
| цена не восстанавливается после нового наблюдения с ценой | FAILED (failures=2) |
| в отчёт пишется не тот mark, что ушёл в этап 1 | FAILED (failures=34) |
| признак применения цены: передана = применена | FAILED (failures=18) |
| заглушки не перечисляются | FAILED (failures=2) |
| область отчёта этапа 1 всегда полная | FAILED (failures=11) |
| аргументы вызова делят объекты с отчётом варианта | FAILED (failures=1) |
| запись с available_ts == cutoff скрыта | FAILED (failures=49, errors=5) |
| точный повтор исполнения считается дважды | FAILED (failures=4) |
| неизвестный вариант получает цену переоценки | FAILED (failures=34) |

## Контрпример и граница отказа

**Зеркальное исполнение.** Объём 2, partial. Источник `ledger-a` сообщает A1: 0.5@110 в момент 20. Источник `ledger-b` сообщает то же самое исполнение как B1 со своей записью. Модуль считает два исполнения: вариант `known`, остаток 1, хотя настоящий остаток 1.5. Обе строки журнала помечены `cross_source_tie`, в результате стоит `fill_contract.sources: "disjoint_additive"`, но число выдано. Отказ появляется, только когда сумма превышает объём входа (`OVERFILL`): два таких отчёта по 1.5 дают отказ. Проверяется тестом `test_mirrored_execution_is_not_detected_unless_it_overfills`. Отказывать при любом совпадении времени, объёма и цены в двух источниках я не стала: два настоящих одинаковых исполнения в один момент законны, и такой отказ зависел бы от шага времени. Снять границу может только вход: объявление, какие источники дублируют друг друга. Такого поля в схеме нет.

**Хвост потока без сверки** (сохранён с этапа 2). Без сверки и без `max_checkpoint_age` недоставленный последний отчёт не виден: вариант известен по полученным отчётам, `complete_through` равен `null`. С несколькими источниками то же верно для каждого потока отдельно, а сверка соседнего источника этого не исправляет. Проверяется `test_checkpoint_of_one_source_says_nothing_about_another`.

Граница отказа. Неверный общий ввод даёт исключение без результата. Причина внутри одного варианта даёт результат с причиной у этого варианта и с числами у другого. Число разности появляется, только когда оба варианта известны и этап 1 вернул `final` или `estimate`.

## Ограничения

1. Источники считаются непересекающимися. Зеркальное исполнение под разными ID и записями не обнаруживается, пока не превышен объём входа.
2. Без сверки и без `max_checkpoint_age` полнота хвоста каждого потока не проверяется. По умолчанию предел не задан.
3. Сверка — утверждение источника. Проверяется её согласованность с видимыми отчётами и с историей, но не истинность.
4. При `CHECKPOINT_CONFLICT` снимаются все сверки потока, в том числе согласованные между собой. Какая из записей неверна, модуль не определяет.
5. При `FILL_ORDER` и `CHECKPOINT_CONFLICT` объёмы спорных по времени исполнений остаются в остатке со статусом `upper_bound`: объём и принадлежность записи однозначны, сомнительно только время.
6. `FILL_CONFLICT`, `FILL_ORDER`, `ORIGIN_UNDECLARED`, `FILL_INVALID`, `CHECKPOINT_CONFLICT` данными внутри сценария не снимаются. Записи с исправлением или отменой в схеме нет.
7. Порядок исполнений разных источников в один момент условен. На суммы он не влияет, пока цена входа одна и нет расчётов, зависящих от пути. Для проскальзывания и просадки (следующие этапы) это придётся решать заново.
8. Пути в свидетельствах позиционны: при перестановке входа они меняются. Сравнивать отчёты разных перестановок нужно без полей `path`, `paths` и `evidence`.
9. Цена после позднего наблюдения без цены не применяется даже у закрытых вариантов, где она не нужна. На суммы это не влияет, в отчёте видно как `mark.price: null`.
10. В `stage1_calls` аргументы повторены в каждом вызове целиком. Вывод этапа 1 по варианту вне `reads` результатом не является.
11. Этап 1 принимает в full одно исполнение на весь объём. Дробное full или full из двух источников даёт `STAGE1_FULL_CONTRACT`. Этап 1 я не меняла.
12. В confirmed не проверяется связь исполнений с ценами и с моментом входа: времени входа в схеме нет.
13. Ограничения №1321 для modeled сохраняются: нет проскальзывания, в баре нет `open`, заявка исполняется один раз, перебор равных приоритетов ограничен 120 порядками.
14. Сопоставления с A1 и проскальзывания нет, это следующий этап. Проверка только на собственной синтетике. Порча кода покрывает 27 правок, а не все возможные. Режим `modeled` в этом этапе заново не разбирался, проверено только его совпадение с №1321.

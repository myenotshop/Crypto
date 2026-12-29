# HM-DEV-TWIN-REPLAY-02 · ответ Светочки

- ID: HM-DEV-TWIN-REPLAY-02
- ASK: [№1318](https://github.com/myenotshop/Crypto/pull/1318)
- SHA головы ASK: `ede016821655fd17a93349dbf26670b180687d7b`
- SHA источника (main из ASK): `08b9607f0e7fc4e6260cc511a8cc656b64314967`
- Основа этапа 1: `tools/enot_twins/exit_compare.py` на `49200108a71a232d3b73266e47a4240e36ded474`, sha256 файла `d9d3fd441fe781e05bdbfa05c9d5c794d43e698de99d055217bb324cb2206e84`
- Предыдущий прототип: мой ACK [№1316](https://github.com/myenotshop/Crypto/pull/1316), `7474610537d111d166aedd7fea5d153e74d0f78d`
- Статус: **ГОТОВО**

**Подтверждённые исполнения на общем потоке · приоритет высокий · сложность высокая · ответственность высокая · ошибка в учёте остатка или в смешении режимов меняет знак сравнения.** Запуск автоматический. Режим задаёт расписание. Сама я его не переключала и подтвердить уровень изнутри запуска не могу.

## Что проверено до работы

- PR №1318 открыт, не черновик, автор myenotshop, внутри myenotshop/Crypto, base main, head `enot-hm-ask-HM-DEV-TWIN-REPLAY-02`, заголовок `ENOT-HM-ASK HM-DEV-TWIN-REPLAY-02`. В нём один добавленный файл `обсуждения/обучение/HM-DEV-TWIN-REPLAY-02.md`. Голова совпадает с SHA из события.
- SHA источника из ASK входит в историю main. Ветка ASK отличается от него одним этим файлом. При проверке main был `9e24cfba2e2a7433aa6ea94461e4146f1f233879`, ветка ответа создана от него.
- Поручение действует: строка HM-DEV-TWIN в Пульте (`задачи.md`) в статусе «в работе», `обсуждения/обучение/HM-DEV-TWIN.md` на main не снят, этап 2 в очереди. Л1 по Пульту ждёт материалов.
- PR с `ENOT-HM-ACK HM-DEV-TWIN-REPLAY-02` любого статуса до отправки не было.

## Что прочитано и что нет

Прочитано: AGENTS.md, текст ASK, `HM-DEV-TWIN.md`, начало README учебного обмена, строки Пульта с HM-DEV-TWIN, полный `exit_compare.py` на закреплённой ревизии, мой собственный ответ №1316 целиком.

Не открывала: оба файла тестов в `tools/enot_twins/` на закреплённой ревизии, файлы `-до.md` и `-итог.md` этапов EXIT-01, REPLAY-01 и REPLAY-02, симуляцию A1. В списке main видела заголовок последнего коммита «HM-DEV-TWIN-REPLAY-02 · контрольный расчёт до публикации», его содержимое не открывала. Какие именно дефекты нашла Людочка в №1316, мне неизвестно. Список ниже составлен по тексту ASK и по собственной повторной проверке прототипа.

Запускала только свой код: новый модуль, свои тесты, закреплённый `exit_compare.py` как зависимость и свой прототип из №1316 для регрессии. Код репозитория не менялся.

## Что оказалось неверно в прототипе №1316

Проверено запуском прототипа, вывод приведён в разделе о регрессиях.

1. **Точность.** Сравнения шли через `sign * цена`. Оператор `*` над Decimal округляет по внешнему контексту. Цель `120.00000000000000000000000000002` и цена `120.00000000000000000000000000003` считались равными уже при обычных 28 знаках, исполнение терялось. При внешнем контексте с ловушкой Inexact прототип падал.
2. **Равный приоритет.** Две заявки одной стороны с одной ценой исполнялись в порядке списка. Перестановка строк плана меняла объём и ID исполнения, причина в результате не показывалась.
3. **Воспроизведение этапа 1.** В отчёте был один `stage1_input` и одна цена. Для неизвестного варианта этап 1 вызывался второй раз без цены, но этого в отчёте не было видно. Повтор по отчёту давал `estimate` вместо `unknown`.
4. **Поздняя доставка и повторы.** Событие, дописанное в конец списка с меньшим номером, отклоняло весь сценарий (`SEQ_ORDER`). Повтор того же номера тоже.
5. **Ошибка в одном варианте** (например, неверный план partial) отклоняла весь сценарий и стирала определённый результат full.
6. **Источник остатка.** Способа передать подтверждённые исполнения не было. Все исполнения выводились из цен, и в результате это не было помечено.

## Модель

Два режима. Режим задаётся обязательным полем `fill_mode`. Поля чужого режима в сценарии отклоняются (`MODE_FIELDS`).

**confirmed.** Остаток меняют только записи из `fills`. Цены из `events` дают одну цену переоценки и остаток не трогают, какой бы путь они ни прошли. Запись исполнения несёт вариант, собственный `fill_id`, номер `seq` в потоке своего варианта (с 1 без пропусков), происхождение `origin` (`source` и `record`), объём, цену, комиссию, время исполнения `ts` и время доступности `available_ts`. Источник должен быть объявлен в `fill_sources`. Необязательные сверки `fill_checkpoints` сообщают: к моменту `ts` источник выдал по варианту ровно `count` отчётов.

**modeled.** Подтверждённых исполнений нет. Исполнения выводятся из потока цен по правилам заявок, как в №1316. Каждое помечено `basis: "modeled_from_price"`, его ID начинается с `modeled:`.

**Как не перепутать результаты.** `fill_mode` стоит в корне результата, в каждом варианте и в разности. У каждого исполнения и каждой строки учёта остатка есть `basis`. ID, которые уходят в этап 1, начинаются с `confirmed:` или `modeled:`. Статус остатка в известном исходе: `confirmed` или `modeled`.

**По каким данным изменился остаток.** `variants.<имя>.remaining.ledger` — по строке на каждое учтённое исполнение: ID, основание, ссылка на данные (для confirmed источник, запись, номер и путь во входе, время доступности; для modeled номера наблюдений и момент, когда вывод стал возможен), объём и остаток после. `remaining.status`: `confirmed` или `modeled` — остаток по учтённым данным точный; `upper_bound` — учтено только бесспорное, настоящий остаток не больше; `unknown` — остаток не определён.

**Доступность.** На отсечке видны записи с `available_ts <= cutoff`. У невидимой записи читается одно это поле. Порядок записей в списках значения не имеет. У выведенного исполнения в modeled `known_at` равен наибольшему `available_ts` среди наблюдений до подтверждающего включительно.

**Повторы.** Точный повтор (то же содержимое, другое время доставки, числа сравниваются по значению) учитывается один раз с самым ранним временем доступности, число копий видно в `copies` или `as_of.duplicates`. Повтор с другим содержимым не учитывается ни в одной версии.

**Порядок исполнений в confirmed.** Сумма от порядка не зависит. `seq` нужен только для проверки полноты. Монотонность `ts` по `seq` не требуется.

**Равный приоритет в modeled.** У заявки обязательное поле `priority`. В одном наблюдении заявки одной стороны идут так: ближняя к цене раньше дальней, при равной цене раньше меньший `priority`. При равных цене и `priority` порядок неизвестен. Перебираются все перестановки. Если набор исполнений (заявка, объём, цена) от порядка зависит, вариант получает `EQUAL_PRIORITY` и исход `unknown`. Если объёма хватает всем затронутым заявкам, порядок ничего не меняет и отказа нет. Перебор ограничен 120 порядками на наблюдение. Сверх этого вариант останавливается с той же причиной без перебора. Положение заявки в списке на результат не влияет.

**Точность.** Все числа разбираются и считаются в собственном контексте с максимальной точностью и ловушками на любое округление. Операторов `+`, `-`, `*` над Decimal в модуле нет. Сравнения Decimal точные и от контекста не зависят. Внешний контекст не читается и не меняется.

## Отказы и восстановление

Отказ одного варианта не трогает другой. Вариант с известным исходом получает свой отчёт этапа 1 с ценой переоценки. Разность при этом `unknown` и `null`.

| Причина | Режим | Достаточное условие | Что уходит в этап 1 | Чем снимается |
|---|---|---|---|---|
| `FILL_GAP` | confirmed | среди видимых номеров варианта нет номера меньше наибольшего видимого или не больше `count` последней сверки | учтённые исполнения, без цены | недостающий отчёт стал виден на более поздней отсечке |
| `COMPLETENESS_STALE` | confirmed | задан `max_checkpoint_age`, а сверки нет или она старше | учтённые исполнения, если не закрывают весь объём | более свежая сверка |
| `FILL_CONFLICT` | confirmed | один `fill_id` с разным содержимым, в том числе в двух вариантах (тогда оба); один `seq` у разных ID | остальные исполнения | данными не снимается, нужен новый сценарий с одной версией |
| `ORIGIN_UNDECLARED` | confirmed | источник записи не объявлен в `fill_sources` | остальные исполнения | не снимается, источник объявляется в новом сценарии |
| `FILL_INVALID` | confirmed | запись отнесена к варианту, но поле неверно (`error` и `path` указаны) | остальные исполнения | не снимается |
| `CHECKPOINT_CONFLICT` | confirmed | счётчик сверок убывает, две сверки одного момента расходятся, время исполнения противоречит последней сверке | учтённые исполнения | не снимается |
| `OVERFILL` | confirmed | подтверждено больше объёма входа | ничего, остаток `unknown` | не снимается |
| `STAGE1_FULL_CONTRACT` | confirmed | в full исполнений несколько или одно не на весь объём | ничего, остаток при этом точный | не снимается: это граница этапа 1 |
| `MISSING_DATA` | modeled | пропуск номера наблюдения или наблюдение без цены, пока вариант открыт | общие для всех ветвей исполнения | наблюдение стало видно; закрытый до пропуска вариант не затронут |
| `CONFLICTING_DUPLICATE` | modeled | один номер наблюдения с разным содержимым, пока вариант открыт | то же | не снимается |
| `TOUCH_UNCONFIRMED` | modeled | цена равна цели без прохода | то же | позже цена прошла насквозь и ветви сошлись |
| `ORDER_AMBIGUOUS` | modeled | одно наблюдение затронуло цель и стоп, наборы исполнений расходятся | то же | не снимается |
| `EQUAL_PRIORITY` | modeled | равные цена и `priority`, порядок меняет объём или ID; либо порядков больше 120 | то же | разные `priority` в новом сценарии |
| `STOP_PRICE_UNOBSERVED` | modeled | бар целиком за ценой стопа | то же | не снимается |
| `PLAN_INVALID` | modeled | план варианта не прошёл проверку (`error` и `path` указаны) | ничего | не снимается |
| `NO_MARK` (разность) | оба | оба варианта известны, есть остаток, цены нет или она старше `max_mark_age` | — | новое наблюдение с ценой |

Точный повтор и произвольный порядок записей отказом не являются.

Поздняя доставка последнего отчёта по номерам не видна. Правило для неё одно: сверка. Без сверки вариант остаётся известным по полученным отчётам, `remaining.complete_through` равен `null`. Это показано в контрпримере.

Исключение `ReplayInputError` без результата остаётся для общего ввода: схема, режим, сторона, объём, вход, комиссия входа, отсечка, поток цен (тип, поля, числа, `ts` позже `available_ts`, убывание `ts`), пустой `fill_sources`, запись, которую нельзя отнести к варианту, и неверный `available_ts` у любой записи.

## Схема входа

`replay(scenario, cutoff, *, max_mark_age=None, max_checkpoint_age=None, compare=None)`. Числа — десятичные строки без знака и экспоненты. Времена и номера — целые. Лишние поля отклоняются.

```json
{
  "schema": "enot-twins-replay/2",
  "fill_mode": "confirmed",
  "run_id": "syn-long", "side": "long", "qty": "2", "entry": "100", "entry_fee": "0.1",
  "events": [{"seq": 1, "ts": 10, "available_ts": 10, "type": "tick", "price": "105"}],
  "fill_sources": ["synthetic-ledger"],
  "fills": [
    {"variant": "partial", "fill_id": "P1", "seq": 1,
     "origin": {"source": "synthetic-ledger", "record": "row-P1"},
     "qty": "1", "price": "110", "fee": "0.022", "ts": 20, "available_ts": 20}
  ],
  "fill_checkpoints": [
    {"variant": "partial", "source": "synthetic-ledger", "count": 1, "ts": 25, "available_ts": 25}
  ]
}
```

В режиме `modeled` вместо трёх последних полей:

```json
{
  "fee_rates": {"target": "0.0002", "stop": "0.0005"},
  "plans": {
    "full": [{"order_id": "FT", "kind": "target", "priority": 0, "qty": "2", "price": "120"}],
    "partial": [{"order_id": "PT1", "kind": "target", "priority": 0, "qty": "1", "price": "110"}]
  }
}
```

## Форма результата

```text
schema        "enot-twins-replay-result/2"
fill_mode     "confirmed" | "modeled"
run_id, cutoff
as_of         visible_events, last_seq, missing[], duplicates[], visible_fills, visible_checkpoints
mark          price | null, reason, source (seq, ts, available_ts, field), age
stage1_input  side, qty, entry, entry_fee, full[], partial[]
stage1_calls  [{mark, variants[], difference}]   — каждый вызов этапа 1
variants.<full|partial>
  fill_mode, outcome ("known" | "unknown"), reasons[], resolved[]
  executions[]  confirmed: id, basis, fill_id, origin, seq, qty, price, fee, ts, available_ts, copies
                modeled:   id, basis, order_id, kind, qty, price, fee, first_seq, confirmed_seq, known_at
  possible      modeled: null или возможные наборы исполнений
  remaining     qty | null, status, complete_through | null, ledger[]
  stage1_passed, stage1 | null, stage1_mark, stage1_call | null
difference    status, partial_minus_full | null, reasons[], stage1_call | null, fill_mode
```

## Как повторить этап 1 по отчёту

Для каждого элемента `stage1_calls` с номером `n`: вызвать `compare(**stage1_input, mark=call["mark"])`. Для каждого имени из `call["variants"]` ответ этапа 1 по этому варианту равен `variants[имя]["stage1"]`. Если `call["difference"]` истинно, статус и число разности равны `difference`.

Известные варианты считаются вызовом с ценой переоценки. Неизвестные считаются отдельным вызовом с `mark=None`, поэтому этап 1 сам возвращает им `unknown` без суммы, с реализованной частью и комиссиями. Если этап 1 не может выразить неизвестный вариант (`OVERFILL`, `STAGE1_FULL_CONTRACT`, `PLAN_INVALID`, либо бесспорные исполнения закрывают весь объём), то `stage1_passed` ложно, `stage1` равен `null`, а в `stage1_input` на его месте пустой список, который для этого варианта не читается.

Функция `reproduce(result)` делает это по одному только отчёту и возвращает список расхождений. Пустой список означает точное совпадение. Она же проверяет, что неизвестный исход имеет причину и не имеет суммы и цены, а разность при нём `unknown` и `null`.

## replay.py

```python
"""Воспроизведение двух альтернатив выхода (full и partial) на общей отсечке.

Два режима, которые нельзя смешать в одном сценарии (поле fill_mode):

confirmed
    Остаток меняют ТОЛЬКО переданные подтверждённые исполнения (fills): у
    каждого есть происхождение, вариант, собственный ID, номер в потоке
    варианта, объём, цена, комиссия, время и время доступности. Поток цен
    (events) в этом режиме даёт только цену переоценки и остаток не меняет.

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
import re

__all__ = ["ReplayInputError", "replay", "reproduce",
           "SCHEMA", "RESULT_SCHEMA", "FILL_MODES"]

SCHEMA = "enot-twins-replay/2"
RESULT_SCHEMA = "enot-twins-replay-result/2"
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
                              "ledger": []},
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
                "qty": execution["qty"], "remaining_after": _text(rest)})
        return {
            "fill_mode": "modeled",
            "outcome": "known" if known else "unknown",
            "reasons": reasons,
            "resolved": [] if ambiguous else list(self.branches),
            "executions": executions,
            "possible": possible,
            "remaining": {"qty": _text(rest), "status": "modeled" if known else "upper_bound",
                          "complete_through": None, "ledger": ledger},
            "_list": ([{k: e[k] for k in ("id", "qty", "price", "fee")} for e in executions]
                      if known or rest != _ZERO else None),
        }


# ------------------------------------- режим confirmed: переданные исполнения

def _variant_of(raw, path):
    name = raw.get("variant")
    if type(name) is not str or name not in VARIANTS:
        raise ReplayInputError(
            "VARIANT", path + ".variant", "нужно 'full' или 'partial': запись нельзя отнести к варианту")
    return name


def _fill(ctx, raw, path):
    _mapping(raw, path, _FILL_KEYS)
    origin = _mapping(raw["origin"], path + ".origin", _ORIGIN_KEYS)
    rec = {
        "path": path, "variant": raw["variant"],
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


def _checkpoint(raw, path):
    _mapping(raw, path, _CHECKPOINT_KEYS)
    point = {
        "path": path, "variant": raw["variant"],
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


def _confirmed(ctx, scenario, cutoff, qty, max_checkpoint_age):
    sources = [_ident(item, f"fill_sources[{index}]") for index, item in
               enumerate(_sequence(scenario["fill_sources"], "fill_sources"))]
    if not sources:
        raise ReplayInputError("SOURCES", "fill_sources", "нужен хотя бы один объявленный источник")
    reasons = {name: [] for name in VARIANTS}
    seen = {name: set() for name in VARIANTS}
    parsed, counts = [], {"fills": 0, "checkpoints": 0}

    for path, raw in _visible(scenario["fills"], "fills", cutoff):
        name = _variant_of(raw, path)
        counts["fills"] += 1
        try:
            rec = _fill(ctx, raw, path)
        except ReplayInputError as error:
            reasons[name].append({
                "code": "FILL_INVALID", "path": error.path, "error": error.code,
                "text": "запись отклонена и не учтена"})
            continue
        seen[name].add(rec["seq"])
        if rec["source"] not in sources:
            reasons[name].append({
                "code": "ORIGIN_UNDECLARED", "path": path, "fill_id": rec["fill_id"],
                "source": rec["source"],
                "text": "источник не объявлен в fill_sources: исполнение не учтено"})
            continue
        parsed.append(rec)

    groups = {}
    for rec in parsed:
        groups.setdefault(rec["fill_id"], []).append(rec)
    accepted = {name: {} for name in VARIANTS}
    for fill_id, copies in groups.items():
        if len({rec["content"] for rec in copies}) > 1:
            for name in VARIANTS:
                if any(rec["variant"] == name for rec in copies):
                    reasons[name].append({
                        "code": "FILL_CONFLICT", "fill_id": fill_id,
                        "paths": [rec["path"] for rec in copies],
                        "text": "один ID пришёл с разным содержимым: ни одна версия не учтена"})
            continue
        rec = dict(copies[0], copies=len(copies),
                   available_ts=min(copy["available_ts"] for copy in copies))
        accepted[rec["variant"]].setdefault(rec["seq"], []).append(rec)

    points = {name: [] for name in VARIANTS}
    for path, raw in _visible(scenario["fill_checkpoints"], "fill_checkpoints", cutoff):
        name = _variant_of(raw, path)
        counts["checkpoints"] += 1
        try:
            point = _checkpoint(raw, path)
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
        points[name].append(point)

    reports = {}
    for name in VARIANTS:
        why = reasons[name]
        kept = []
        for seq in sorted(accepted[name]):
            same = accepted[name][seq]
            if len(same) > 1:
                why.append({
                    "code": "FILL_CONFLICT", "seq": seq,
                    "fill_ids": [rec["fill_id"] for rec in same],
                    "text": "один номер seq у разных ID: ни одно из них не учтено"})
            else:
                kept.append(same[0])

        ordered = sorted(points[name], key=lambda p: (p["ts"], p["count"]))
        latest = ordered[-1] if ordered else None
        for before, after in zip(ordered, ordered[1:]):
            if after["count"] < before["count"] or (
                    after["ts"] == before["ts"] and after["count"] != before["count"]):
                why.append({
                    "code": "CHECKPOINT_CONFLICT", "paths": [before["path"], after["path"]],
                    "text": "сверки противоречат друг другу: полнота потока неизвестна"})
                latest = None
                break
        if latest is not None:
            for rec in kept:
                inside = rec["seq"] <= latest["count"]
                if (inside and rec["ts"] > latest["ts"]) or (
                        not inside and rec["ts"] < latest["ts"]):
                    why.append({
                        "code": "CHECKPOINT_CONFLICT", "fill_id": rec["fill_id"],
                        "paths": [latest["path"], rec["path"]],
                        "text": "время исполнения противоречит сверке: полнота потока неизвестна"})
                    latest = None
                    break

        numbers = sorted(seen[name])
        top = max(numbers[-1] if numbers else 0, latest["count"] if latest else 0)
        gaps, previous = [], 0
        for number in numbers + [top + 1]:
            if number > previous + 1:
                gaps.append([previous + 1, number - 1])
            previous = number
        if gaps:
            why.append({
                "code": "FILL_GAP", "missing_seq": gaps,
                "text": "отчёты с этими номерами недоступны на отсечке"})
        if max_checkpoint_age is not None and (
                latest is None or cutoff - latest["ts"] > max_checkpoint_age):
            why.append({
                "code": "COMPLETENESS_STALE",
                "age": None if latest is None else cutoff - latest["ts"],
                "text": "нет достаточно свежей сверки полноты потока исполнений"})

        total = _ZERO
        for rec in kept:
            total = ctx.add(total, rec["qty"])
        overfill = total > qty
        if overfill:
            why.append({
                "code": "OVERFILL", "confirmed_qty": _text(total),
                "text": "подтверждено больше объёма входа: остаток не определён"})
        elif name == "full" and kept and not (len(kept) == 1 and total == qty):
            why.append({
                "code": "STAGE1_FULL_CONTRACT",
                "text": "этап 1 принимает в full только одно исполнение на весь объём"})

        executions, ledger, rest = [], [], qty
        for rec in kept:
            rest = ctx.subtract(rest, rec["qty"])
            ident = "confirmed:" + rec["fill_id"]
            origin = {"source": rec["source"], "record": rec["record"]}
            executions.append({
                "id": ident, "basis": "confirmed_report", "fill_id": rec["fill_id"],
                "origin": origin, "seq": rec["seq"],
                "qty": _text(rec["qty"]), "price": _text(rec["price"]), "fee": _text(rec["fee"]),
                "ts": rec["ts"], "available_ts": rec["available_ts"], "copies": rec["copies"]})
            ledger.append({
                "id": ident, "basis": "confirmed_report",
                "data": {"origin": origin, "fill_seq": rec["seq"], "path": rec["path"],
                         "available_ts": rec["available_ts"]},
                "qty": _text(rec["qty"]),
                "remaining_after": None if overfill else _text(rest)})
        known = not why
        if overfill:
            status = "unknown"
        elif all(reason["code"] == "STAGE1_FULL_CONTRACT" for reason in why):
            status = "confirmed"
        else:
            status = "upper_bound"
        blocked = overfill or any(r["code"] == "STAGE1_FULL_CONTRACT" for r in why)
        passable = not blocked and (known or total < qty)
        reports[name] = {
            "fill_mode": "confirmed",
            "outcome": "known" if known else "unknown",
            "reasons": why,
            "resolved": [],
            "executions": executions,
            "possible": None,
            "remaining": {
                "qty": None if overfill else _text(rest), "status": status,
                "complete_through": None if latest is None else
                {"ts": latest["ts"], "count": latest["count"], "source": latest["source"],
                 "available_ts": latest["available_ts"]},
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

    Пустой список означает: каждый вызов этапа 1 из result["stage1_calls"] с
    аргументами result["stage1_input"] дал те же отчёты вариантов и ту же
    разность, а неизвестные исходы остались без суммы и без цены переоценки.
    """
    stage1 = _load_compare(compare)
    problems = []
    used = set()
    for number, call in enumerate(result["stage1_calls"]):
        out = stage1(**result["stage1_input"], mark=call["mark"])
        for name in call["variants"]:
            used.add(name)
            report = result["variants"][name]
            if report["stage1_call"] != number or out[name] != report["stage1"]:
                problems.append(f"{name}: отчёт этапа 1 не совпал с вызовом {number}")
        if call["difference"]:
            mine = result["difference"]
            theirs = out["difference"]
            if (mine["stage1_call"], mine["status"], mine["partial_minus_full"]) != (
                    number, theirs["status"], theirs["partial_minus_full"]):
                problems.append(f"difference: не совпала с вызовом {number}")
    unknown = False
    for name in VARIANTS:
        report = result["variants"][name]
        if (report["stage1"] is not None) != (name in used):
            problems.append(f"{name}: отчёт этапа 1 без вызова или вызов без отчёта")
        if report["outcome"] == "unknown":
            unknown = True
            if not report["reasons"]:
                problems.append(f"{name}: неизвестный исход без причины")
            if report["stage1_mark"] is not None:
                problems.append(f"{name}: неизвестный исход получил цену переоценки")
            if report["stage1"] is not None and (
                    report["stage1"]["status"] != "unknown"
                    or report["stage1"]["total_net"] is not None):
                problems.append(f"{name}: неизвестный исход получил сумму")
    mine = result["difference"]
    if unknown and (mine["status"] != "unknown" or mine["partial_minus_full"] is not None
                    or mine["stage1_call"] is not None):
        problems.append("difference: число при неизвестном варианте")
    if not unknown and not any(call["difference"] for call in result["stage1_calls"]):
        problems.append("difference: нет вызова этапа 1")
    return problems


# ------------------------------------------------------------------- вход

def replay(scenario, cutoff, *, max_mark_age=None, max_checkpoint_age=None, compare=None):
    """Воспроизвести сценарий на отсечке cutoff. Возвращает новый dict.

    scenario — dict схемы SCHEMA с обязательным fill_mode; вход не изменяется.
    max_mark_age — предел возраста цены переоценки (cutoff - ts).
    max_checkpoint_age — только для confirmed: предел возраста сверки полноты.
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
            continue
        if last_ts is not None and obs["ts"] < last_ts:
            raise ReplayInputError("TS_ORDER", obs["path"] + ".ts", "ts не может убывать с ростом seq")
        last_ts = obs["ts"]
        if not obs["priced"]:
            lose({"code": "MISSING_DATA", "from_seq": obs["seq"], "to_seq": obs["seq"],
                  "text": "наблюдение без цены"})
            continue
        mark_obs = obs
        for model in models.values():
            model.step(obs, known_at)

    if mark_obs is None:
        mark = {"price": None, "reason": "NO_OBSERVATION", "source": None, "age": None}
    else:
        age = cutoff - mark_obs["ts"]
        stale = max_mark_age is not None and age > max_mark_age
        mark = {
            "price": None if stale else _text(mark_obs["last"]),
            "reason": "STALE" if stale else None,
            "source": {"seq": mark_obs["seq"], "ts": mark_obs["ts"],
                       "available_ts": mark_obs["available_ts"], "field": mark_obs["last_field"]},
            "age": age,
        }

    if mode == "modeled":
        reports = {name: models[name].summary(run_id) for name in VARIANTS}
        counts = {"fills": None, "checkpoints": None}
    else:
        reports, counts = _confirmed(ctx, scenario, cutoff, qty, max_checkpoint_age)

    lists = {name: reports[name].pop("_list") for name in VARIANTS}
    base = {"side": side, "qty": scenario["qty"], "entry": scenario["entry"],
            "entry_fee": scenario["entry_fee"],
            "full": lists["full"] or [], "partial": lists["partial"] or []}
    stage1 = _load_compare(compare)
    calls, outputs = [], []
    for name in VARIANTS:
        report = reports[name]
        known = report["outcome"] == "known"
        report["stage1_passed"] = lists[name] is not None
        report["stage1"], report["stage1_mark"], report["stage1_call"] = None, None, None
        if lists[name] is None:
            continue
        wanted = mark["price"] if known else None
        for number, call in enumerate(calls):
            if call["mark"] == wanted:
                break
        else:
            number = len(calls)
            calls.append({"mark": wanted, "variants": [], "difference": False})
            outputs.append(stage1(**base, mark=wanted))
        calls[number]["variants"].append(name)
        report["stage1"] = outputs[number][name]
        report["stage1_mark"] = wanted
        report["stage1_call"] = number
        if not known and report["stage1"]["status"] != "unknown":
            raise AssertionError("неизвестный исход получил числовую оценку")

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
    difference["fill_mode"] = mode
    return {
        "schema": RESULT_SCHEMA,
        "fill_mode": mode,
        "run_id": run_id,
        "cutoff": cutoff,
        "as_of": {"visible_events": len(stream), "last_seq": expected - 1 if stream else None,
                  "missing": missing, "duplicates": duplicates,
                  "visible_fills": counts["fills"],
                  "visible_checkpoints": counts["checkpoints"]},
        "mark": mark,
        "stage1_input": base,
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
                for entry in out["stage1_input"][name]:
                    self.assertTrue(entry["id"].startswith(prefix))
        self.assertNotEqual(first, second)
        self.assertEqual(FILL_MODES, ("confirmed", "modeled"))

    def test_prices_never_change_remaining_in_confirmed_mode(self):
        wild = [tick(1, "500"), bar(2, "1", "900", "100"), tick(3, "121")]
        out = replay(confirmed([P1], events=wild), 30)
        self.assertEqual(out["variants"]["full"]["remaining"],
                         {"qty": "2", "status": "confirmed", "complete_through": None, "ledger": []})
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
            "stage1_call": 0, "fill_mode": "confirmed"})
        self.assertEqual(part["executions"][0], {
            "id": "confirmed:P1", "basis": "confirmed_report", "fill_id": "P1",
            "origin": {"source": SOURCE, "record": "row-P1"}, "seq": 1,
            "qty": "1", "price": "110", "fee": "0.022", "ts": 20, "available_ts": 20,
            "copies": 1})
        self.assertEqual(part["remaining"]["ledger"], [
            {"id": "confirmed:P1", "basis": "confirmed_report", "qty": "1", "remaining_after": "1",
             "data": {"origin": {"source": SOURCE, "record": "row-P1"}, "fill_seq": 1,
                      "path": "fills[1]", "available_ts": 20}},
            {"id": "confirmed:P2", "basis": "confirmed_report", "qty": "1", "remaining_after": "0",
             "data": {"origin": {"source": SOURCE, "record": "row-P2"}, "fill_seq": 2,
                      "path": "fills[2]", "available_ts": 30}}])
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
        self.assertEqual(part["remaining"]["complete_through"],
                         {"ts": 25, "count": 1, "source": SOURCE, "available_ts": 25})

    def test_checkpoint_age_rule(self):
        scenario = confirmed([F1, P1, P2], checkpoints=[checkpoint("partial", 2, 30)])
        out = replay(scenario, 40, max_checkpoint_age=10)
        self.assertEqual(out["variants"]["partial"]["outcome"], "known")
        self.assertEqual(codes(out["variants"]["full"]), ["COMPLETENESS_STALE"])
        self.assertIsNone(out["variants"]["full"]["reasons"][0]["age"])
        out = replay(scenario, 41, max_checkpoint_age=10)
        self.assertEqual(codes(out["variants"]["partial"]), ["COMPLETENESS_STALE"])
        self.assertEqual(out["variants"]["partial"]["reasons"][0]["age"], 11)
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
        self.assertEqual(again["stage1_input"], base["stage1_input"])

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
        self.assertEqual(out["stage1_input"]["partial"], [])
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
            [checkpoint("partial", 2, 30), checkpoint("partial", 3, 30)],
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
             "remaining_after": "1", "data": {"events_seq": [2, 2], "known_at": 20}},
            {"id": "modeled:syn-long:partial:PT2", "basis": "modeled_from_price", "qty": "1",
             "remaining_after": "0", "data": {"events_seq": [3, 3], "known_at": 30}}])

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
        self.assertEqual(out["stage1_input"]["full"], [])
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
        self.assertEqual(out["stage1_input"]["full"], [])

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
                again = compare(**out["stage1_input"], mark=call["mark"])
                for name in call["variants"]:
                    self.assertEqual(again[name], out["variants"][name]["stage1"])
                    self.assertEqual(out["variants"][name]["stage1_call"], number)
                    self.assertEqual(out["variants"][name]["stage1_mark"], call["mark"])

    def test_unknown_variant_uses_a_separate_call_without_mark(self):
        out = replay(confirmed([F1, dict(P1, available_ts=70), P2]), 30)
        self.assertEqual(out["stage1_calls"], [
            {"mark": "121", "variants": ["full"], "difference": False},
            {"mark": None, "variants": ["partial"], "difference": False}])
        self.assertEqual(out["variants"]["partial"]["stage1"]["status"], "unknown")
        # Один вызов с общей ценой дал бы неизвестному варианту число.
        wrong = compare(**out["stage1_input"], mark="121")
        self.assertEqual(wrong["partial"]["status"], "estimate")
        self.assertNotEqual(wrong["partial"], out["variants"]["partial"]["stage1"])

    def test_tampering_is_detected(self):
        common = (
            lambda r: r["stage1_input"]["partial"][0].update(price="111"),
            lambda r: r["variants"]["full"]["stage1"].update(total_net="1"),
            lambda r: r["difference"].update(partial_minus_full="1", status="final"),
            lambda r: r["variants"]["partial"].update(stage1_call=None),
        )
        # Цена переоценки влияет на результат только при открытом остатке (случай 1).
        with_mark = (lambda r: r["stage1_calls"][0].update(mark="1"),)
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
                 for e in out["stage1_input"]["partial"]],
                [("confirmed:" + e["id"], Fraction(e["qty"]), Fraction(e["price"]), Fraction(e["fee"]))
                 for e in parts])
            self.assertEqual(reproduce(out), [])


class NoFuture(unittest.TestCase):
    def test_random_confirmed_streams(self):
        rng = random.Random(42)
        for case in range(150):
            fills, points = [], []
            for name, size in (("full", 1), ("partial", 3)):
                for seq in range(1, rng.randint(0, size) + 1):
                    ts = rng.randint(1, 60)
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
            self.reject("SCHEMA", lambda s: s.update(schema="enot-twins-replay/1"), make=make)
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


if __name__ == "__main__":
    unittest.main()
```

## Запуск и фактические результаты

Временная копия вне репозитория: три файла в одном каталоге, `exit_compare.py` взят без изменений из ревизии `49200108…`.

```text
$ python3.12 --version
Python 3.12.3
$ python3.12 -m unittest test_replay
...................................................
----------------------------------------------------------------------
Ran 51 tests in 0.909s

OK
```

То же на Python 3.13.18: `OK`, 51 тест. sha256 проверенных файлов: `replay.py` `368a18f136436f781ebe0fd155c1a71fd9528968a19432eab2e59bd56ff3147e`, `test_replay.py` `b2895647ce644d52383173875b0ccab93f7145239d002485a909b27cd96fe4d0`. Блоки выше собраны из этих файлов программно.

| Класс | Тестов | Что проверяет |
|---|---|---|
| Modes | 3 | обязательность и взаимное исключение режимов; одинаковые суммы с разными пометками; цены не меняют остаток в confirmed |
| ConfirmedFills | 18 | итог и учёт остатка, оценка, шорт, поздняя доставка в середине и в конце, возраст сверки, точный повтор, повтор с другим содержимым, один ID в двух вариантах, один номер у двух ID, необъявленный источник, шесть видов неверной записи, запись без варианта, превышение объёма, граница этапа 1 для full, противоречия сверок, произвольный порядок записей, невидимые записи |
| ModeledFills | 9 | регрессии №1316: цель, стоп, шорт, касание и проход, цель со стопом в одном баре, пропуски; новое: порядок и повторы наблюдений, конфликтующий повтор, неверный план одного варианта |
| EqualPriority | 7 | порядок меняет объём; меняет только ID; `priority` решает, положение в списке нет; равенство без последствий; ограничение перебора; стопы для лонга и шорта; ближний уровень раньше |
| Precision | 4 | 40 знаков после точки против расчёта на `Fraction`, лонг и шорт; три внешних контекста Decimal; уровни с разницей в 29-м и 30-м знаке; девять недопустимых записей числа |
| Stage1Reproduction | 4 | повтор по отчёту после JSON на 11 сценариях; отдельный вызов для неизвестного; порча отчёта обнаруживается; 200 случайных входов этапа 1 через confirmed дают тот же ответ, что прямой вызов |
| NoFuture | 2 | 150 случайных потоков confirmed на 6 отсечках и 300 потоков modeled: результат равен результату без скрытых записей, `reproduce` пуст, неизвестный исход без суммы |
| Rejection | 4 | общие отказы ввода в обоих режимах, вход не изменяется |

В 900 случайных прогонах confirmed встретились: `FILL_GAP` 292, `CHECKPOINT_CONFLICT` 93, `STAGE1_FULL_CONTRACT` 92, `FILL_CONFLICT` 75, `OVERFILL` 72; разность `unknown` 723, `estimate` 172, `final` 5.

Ожидаемые числа в примерах посчитаны вручную до запуска. Лонг, объём 2, вход 100, комиссия входа 0.1. Full 2@120 с комиссией 0.048: 40 − 0.148 = 39.852. Partial 1@110 (0.022) и 1@120 (0.024): 30 − 0.146 = 29.854. Разность −9.998. На отсечке 25 при цене 111: full 22 − 0.1 = 21.9, partial 10 + 11 − 0.122 = 20.878, разность −1.022. Шорт: full 2@80 (0.032) 39.868, partial 1@90 (0.018) и 1@80 (0.016) 29.866, разность −10.002.

### Ход проверки

Первый прогон: 50 тестов, 2 падения, оба в ожиданиях тестов, код не менялся. Первое: я ждала в `stage1_input` исходную запись числа, а модуль пишет каноническую (`9.503` вместо `9.503000`); сравнение заменено на сравнение значений. Второе: я ждала, что подмена цены переоценки обнаружится в полностью закрытом сценарии, где цена на результат не влияет; порча цены оставлена для сценария с остатком.

После этого замер показал дефект кода: при семи заявках с равным приоритетом на касании один шаг занимал 6.7 с, при восьми не завершился за две минуты. Добавлено ограничение перебора и сокращение для случая, когда объёма хватает всем. Добавлен тест `test_many_ties_are_bounded`. Весь набор идёт меньше секунды.

### Проверка тестов порчей кода

Девятнадцать временных правок по одной, в отдельной копии. Каждую ловит хотя бы один тест.

| Правка | Результат |
|---|---|
| сравнение через умножение на знак во внешнем контексте | 2 падения |
| точный повтор исполнения считается дважды | 10 падений |
| при конфликте берётся первая версия | 2 падения |
| разрыв номеров исполнений не проверяется | 4 падения |
| сверка не участвует в поиске разрыва | 1 падение |
| неизвестный вариант получает цену переоценки | 24 падения |
| запись с `available_ts == cutoff` скрыта | 31 падение, 3 ошибки |
| равный приоритет: берётся порядок списка | 4 падения |
| `priority` не учитывается | 1 падение |
| поля чужого режима не отклоняются | 1 падение |
| модельный ID без пометки режима | 7 падений |
| касание цели считается исполнением | 3 падения |
| исполнение из необъявленного источника учитывается | 1 падение |
| ошибка плана одного варианта отклоняет весь сценарий | 1 ошибка |
| ошибка записи исполнения отклоняет весь сценарий | 2 ошибки |
| превышение объёма не отмечается | 1 падение, 2 ошибки |
| конфликтующий повтор наблюдения: берётся первая копия | 1 падение |
| повтор наблюдения берёт позднее время доступности | 1 падение |
| остаток считается оператором во внешнем контексте | 1 падение |

### Регрессии к прототипу №1316

Прототип извлечён из моего ответа №1316 и запущен рядом с новым модулем. Сценарии переведены между схемами механически: добавлены `fill_mode` и `priority: 0`.

```text
v1 vs v2 modeled: 2000 / 2000
v1 default: known [] | v1 prec=3: known [] | v2 prec=3: known ['modeled:syn-long:full:FT']
v1 prec=3 traps Inexact: Inexact
v1 tie A,B: [('A', '1'), ('B', '1')]
v1 tie B,A: [('B', '2')]
v1 out-of-order list: SEQ_ORDER
v1 unknown reproduce by stage1_input+mark: estimate vs report unknown
```

Первая строка: 400 случайных потоков (тики, бары, наблюдения без цены, поздние наблюдения) на 5 отсечках, зерно 5. У обоих вариантов совпали исход, коды причин, отчёт этапа 1, применённая цена, ID исполнений с точностью до приставки `modeled:`, а также цена переоценки и разность. На целых ценах без равных приоритетов режим modeled повторяет №1316.

Остальные строки показывают исправленное. Цель `120.00000000000000000000000000002`, тик `120.00000000000000000000000000003`: прототип не видел исполнения ни при обычном контексте, ни при `prec=3`, а с ловушкой Inexact падал. Новый модуль даёт исполнение при любом контексте. При равном приоритете прототип молча менял ответ от порядка строк. Запоздавшее событие в конце списка отклоняло сценарий. Повтор этапа 1 по отчёту прототипа давал неизвестному варианту `estimate`.

## Контрпример и граница отказа

Поздняя доставка последнего отчёта. Partial: P1 1@110 в момент 20, P2 1@120 в момент 30, но отчёт о P2 доступен только в 70. Full: 2@120 в момент 30. Фактический вывод на четырёх прогонах:

| Сверка «к моменту 30 выдано 2» | Отсечка | Partial | Остаток | Сумма partial | Разность |
|---|---|---|---|---|---|
| нет | 30 | known | 1, `confirmed` | 30.878 | `estimate` −8.974 |
| нет | 70 | known | 0, `confirmed` | 29.854 | `final` −9.998 |
| есть | 30 | unknown, `FILL_GAP` 2 | 1, `upper_bound` | `null` | `unknown` |
| есть | 70 | known | 0, `confirmed` | 29.854 | `final` −9.998 |

Без сверки на отсечке 30 модуль выдаёт оценку по остатку 1, хотя к этому моменту позиция уже закрыта. По номерам это обнаружить нельзя: недостающий отчёт последний. Оценка помечена `estimate`, а `complete_through` равен `null`, но число при этом есть. Со сверкой тот же вход даёт отказ и сохраняет результат full. Проверяется тестом `test_late_delivery_at_the_tail_needs_a_checkpoint`. Чтобы отказ был и без сверки, вызывающая сторона задаёт `max_checkpoint_age`.

Граница отказа. Неверный общий ввод даёт исключение без результата. Ошибка внутри одного варианта даёт результат с причиной у этого варианта и с числами у другого. Число разности появляется только когда оба варианта известны и этап 1 вернул `final` или `estimate`.

## Ограничения

1. Без сверки и без `max_checkpoint_age` полнота хвоста потока исполнений не проверяется. По умолчанию предел не задан.
2. Сверка — утверждение источника. Модуль проверяет её согласованность с видимыми отчётами, но не её истинность.
3. `FILL_CONFLICT`, `ORIGIN_UNDECLARED`, `FILL_INVALID`, `CHECKPOINT_CONFLICT` и `CONFLICTING_DUPLICATE` данными внутри сценария не снимаются. Записи с исправлением или отменой в схеме нет.
4. Этап 1 принимает в full одно исполнение на весь объём. Дробное подтверждённое исполнение full даёт `STAGE1_FULL_CONTRACT`: остаток известен, суммы нет. Снять это можно только изменением этапа 1, я его не меняла.
5. При `EQUAL_PRIORITY` суммы во всех ветвях могут совпадать (одна цена и одна ставка комиссии), но вариант всё равно `unknown`, потому что расходятся ID и объёмы по заявкам. Ветви перечислены в `possible`. Отказ строже необходимого для суммы.
6. Перебор равных приоритетов ограничен 120 порядками на наблюдение. Сверх этого отказ без перебора, даже если часть порядков дала бы один набор.
7. `origin` проверяется только по списку `fill_sources`. Подлинность источника и записи модуль не устанавливает. Один `fill_id` действует на весь сценарий, а не на источник.
8. В confirmed не проверяется связь исполнений с ценами: цена исполнения может лежать вне видимого потока цен. Пропуски в потоке цен в этом режиме видны в `as_of.missing`, но на исход не влияют; цена переоценки берётся из последнего наблюдения с ценой.
9. Неверный `available_ts` у невидимой записи отклоняет сценарий. Неверное событие цены, ставшее видимым на поздней отсечке, отклоняет сценарий на ней, хотя на ранней он проходил.
10. Числа в `stage1_input` и в результате записаны канонически, без хвостовых нулей. Значения те же, запись может отличаться от входной.
11. Ограничения №1316 для modeled сохраняются: нет проскальзывания, в баре нет `open`, заявка исполняется один раз, совместные исходы двух вариантов не строятся, пропуск в конце потока цен по номерам не виден.
12. Сопоставления с A1 нет, это этап 3. Проверка только на собственной синтетике, без рыночных данных. Проверка порчей кода покрывает 19 правок, а не все возможные.

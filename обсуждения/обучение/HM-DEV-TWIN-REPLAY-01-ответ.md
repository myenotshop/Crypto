# HM-DEV-TWIN-REPLAY-01 · ответ Светочки

- ID: HM-DEV-TWIN-REPLAY-01
- ASK: [№1313](https://github.com/myenotshop/Crypto/pull/1313)
- SHA головы ASK: `b03a0c1baed8be80149e74dce1831770f18381ab`
- SHA источника (main из ASK): `d8d6de1d10a6b0b50ba0e0fa57cb0bb84b4c4613`
- Основа этапа 1: `tools/enot_twins/exit_compare.py` на `49200108a71a232d3b73266e47a4240e36ded474`, sha256 файла `d9d3fd441fe781e05bdbfa05c9d5c794d43e698de99d055217bb324cb2206e84`
- Статус: **ГОТОВО**

**Воспроизведение общего потока · приоритет высокий · сложность высокая · ответственность высокая · ошибка в отсечке по времени может изменить знак сравнения.** Запуск автоматический. Режим задаёт расписание, сама я его не переключала и подтвердить уровень изнутри запуска не могу.

## Что проверено до работы

- PR №1313 открыт, не черновик, автор myenotshop, внутри myenotshop/Crypto, base main, head `enot-hm-ask-HM-DEV-TWIN-REPLAY-01`, заголовок `ENOT-HM-ASK HM-DEV-TWIN-REPLAY-01`. В нём один добавленный файл `обсуждения/обучение/HM-DEV-TWIN-REPLAY-01.md`.
- Общий предок ветки ASK и main совпадает с SHA источника из ASK. При проверке main был `231894f033f0b8774b31dc93251cf388c4ca4d2c`, ветка ответа создана от `f9b6d7662aa00b046b4346497a7b566b7747d542`. Поручение на этой ревизии перепроверено.
- Поручение действует: строка HM-DEV-TWIN в Пульте (`задачи.md`) в статусе «в работе», `обсуждения/обучение/HM-DEV-TWIN.md` на main не снят, этап 2 в очереди.
- PR с `ENOT-HM-ACK HM-DEV-TWIN-REPLAY-01` любого статуса и ветки ответа с этим ID до отправки не было.

## Что прочитано и что нет

Прочитано: AGENTS.md, текст ASK, `HM-DEV-TWIN.md`, начало README учебного обмена (протокол), строки Пульта с HM-DEV-TWIN, полный `exit_compare.py` на закреплённой ревизии. Из `test_exit_compare.py` той же ревизии видела только строки импорта и имена классов, чтобы повторить способ подключения модуля.

Не открывала: `test_exit_compare_independent.py`, `HM-DEV-TWIN-EXIT-01-до.md`, `HM-DEV-TWIN-EXIT-01-итог.md`, `HM-DEV-TWIN-REPLAY-01-до.md`, симуляцию A1 и её REPLAY.md. Их имена видела в списке файлов. Позиция Людочки по этому этапу мне неизвестна.

Известно заранее: контракт этапа 1 из закреплённого файла. Он принимает сторону, объём, вход, комиссию входа, два списка исполнений `id, qty, price, fee` и необязательный `mark`. В `full` допускается не больше одного исполнения на весь объём. Статусы `final`, `estimate`, `unknown`.

## Модель

**Порядок событий.** Поток один на обе альтернативы. Наблюдения нумеруются `seq` с 1 без пропусков, порядок событий задаёт `seq`. `ts` — время наблюдения, оно не убывает с ростом `seq`. `available_ts` — когда наблюдение стало известно, не раньше `ts`.

**Доступность.** На отсечке `cutoff` видны только события с `available_ts <= cutoff`. Отбор идёт до любой другой проверки событий. У невидимого события читается одно поле `available_ts`, остальное содержимое не читается вовсе. Поэтому результат на отсечке одинаков при любом будущем. Пропуск номера среди видимых `seq` означает отсутствующие данные. Сам пропуск виден по номерам, содержимое пропущенного наблюдения не используется.

**Наблюдение.** `tick` несёт одну цену. `bar` несёт `low`, `high`, `close` без порядка внутри. Цена `null` означает наблюдение без цены, это тоже отсутствующие данные.

**Касание и подтверждение.** Альтернативы виртуальные, настоящих отчётов биржи у них нет. Подтверждение выводится из потока цен по правилу.

- `stop` считается стоп-маркетом. Подтверждён, когда неблагоприятный край наблюдения дошёл до цены стопа. Цена исполнения равна цене стопа, если она лежит внутри наблюдения. Если одиночная цена оказалась за стопом, исполнение идёт по этой цене. Если бар целиком лежит за стопом, цена исполнения не наблюдалась, исход варианта неизвестен (`STOP_PRICE_UNOBSERVED`).
- `target` считается лимитной заявкой. Подтверждён только проходом насквозь: благоприятный край строго дальше цены цели. Цена исполнения равна цене цели. Точное касание без прохода подтверждением не считается. Модуль ведёт обе ветви, «исполнено» и «не исполнено» (`TOUCH_UNCONFIRMED`). Если позже цена проходит уровень насквозь и ветви сходятся, исход снова известен. В исполнении остаются `first_seq` (первое касание) и `confirmed_seq` (подтверждение).
- Каждая заявка исполняется один раз объёмом `min(объём заявки, остаток позиции)`. После закрытия позиции остальные заявки варианта не действуют.

**Спорный порядок.** Если один бар затрагивает и цель, и стоп варианта, перебираются все порядки. Внутри одной стороны порядок известен: ближняя цель раньше дальней. Если порядки дают разные наборы исполнений, вариант получает `ORDER_AMBIGUOUS` и исход `unknown`. Порядок по выгоде не выбирается. Если порядок на набор не влияет (позиция уже закрыта, затронута только одна сторона), неопределённости нет.

**Отсутствующие данные.** С первого пропуска открытый вариант дальше не ведётся и получает `MISSING_DATA`. Вариант, закрытый до пропуска во всех ветвях, остаётся известным.

**Mark.** Цена переоценки берётся из последнего видимого наблюдения с ценой: `price` у тика, `close` у бара. В результате указаны `seq`, `ts`, `available_ts`, поле и возраст `cutoff - ts`. Нет наблюдений — `NO_OBSERVATION`. Задан `max_mark_age` и возраст больше — `STALE`. В обоих случаях цена не передаётся.

**Передача в этап 1.** Для варианта с известным исходом передаются его исполнения и mark. Для варианта с неизвестным исходом передаются только исполнения, одинаковые во всех ветвях, а mark не передаётся. Этап 1 сам возвращает для него `unknown` без итоговой суммы, реализованная часть и комиссии сохраняются. Если неизвестен хотя бы один вариант, разность `unknown` и `null` с перечнем причин. Возможные наборы исполнений перечислены в `possible` без выбора между ними.

**Идентификаторы.** `id` исполнения равен `<run_id>:<вариант>:<order_id>`. Он выводится из входа, поэтому тот же сценарий и та же отсечка дают тот же результат и те же ID. Времени, случайности, сети и файлов в модуле нет. `stage1_input` в результате вместе с `mark.price` позволяет повторить вызов этапа 1 отдельно.

## Схема входа

`replay(scenario, cutoff, *, max_mark_age=None, compare=None)`. Все числа — десятичные строки без знака и экспоненты, как в этапе 1. Времена и `seq` — целые. Лишние поля отклоняются.

```json
{
  "schema": "enot-twins-replay/1",
  "run_id": "syn-long-1",
  "side": "long",
  "qty": "2",
  "entry": "100",
  "entry_fee": "0.1",
  "fee_rates": {"target": "0.0002", "stop": "0.0005"},
  "plans": {
    "full": [
      {"order_id": "FT", "kind": "target", "qty": "2", "price": "120"},
      {"order_id": "FS", "kind": "stop", "qty": "2", "price": "90"}
    ],
    "partial": [
      {"order_id": "PT1", "kind": "target", "qty": "1", "price": "110"},
      {"order_id": "PT2", "kind": "target", "qty": "1", "price": "120"},
      {"order_id": "PS", "kind": "stop", "qty": "2", "price": "90"}
    ]
  },
  "events": [
    {"seq": 1, "ts": 10, "available_ts": 10, "type": "tick", "price": "111"},
    {"seq": 2, "ts": 20, "available_ts": 20, "type": "bar", "low": "89", "high": "121", "close": "100"}
  ]
}
```

- `side`: `long` или `short`. `run_id` и `order_id`: латиница, цифры, точка, дефис, подчёркивание, до 64 знаков.
- `fee_rates`: доля от оборота исполнения. Комиссия равна `qty × price × ставка`, считается точно.
- В `full` каждая заявка на весь объём (требование этапа 1). В `partial` объём заявки не больше объёма входа. До 8 заявок на вариант. Каждая цель должна быть выгоднее каждого стопа. План может быть пустым.
- `cutoff` и `max_mark_age` — неотрицательные целые в тех же единицах, что `ts`.
- Ошибка ввода — `ReplayInputError` с полями `code` и `path`. Частичного результата нет.

## Форма результата

```text
schema        "enot-twins-replay-result/1"
run_id, cutoff
as_of         visible_events, last_seq, missing[] (code, from_seq, to_seq, text)
mark          price | null, reason (null | NO_OBSERVATION | STALE), source (seq, ts, available_ts, field), age
stage1_input  side, qty, entry, entry_fee, full[], partial[]   — ровно то, что ушло в этап 1 (кроме mark)
variants.<full|partial>
  outcome     "known" | "unknown"
  reasons[]   причины неизвестности: ORDER_AMBIGUOUS, TOUCH_UNCONFIRMED, MISSING_DATA, STOP_PRICE_UNOBSERVED
  resolved[]  развилки, которые позже сошлись
  executions[] допустимые исполнения: id, order_id, kind, qty, price, fee, first_seq, confirmed_seq
  possible    null или список возможных наборов исполнений
  stage1      отчёт этапа 1 по варианту
  stage1_mark цена, с которой считался этот вариант, или null
difference    status, partial_minus_full | null, reasons[]
```

Результат на примере выше при `cutoff=20`: `full` неизвестен (`ORDER_AMBIGUOUS`, seq 2, возможны FT 2@120 или FS 2@90, в этап 1 ушёл пустой список). В `partial` допустимо одно исполнение PT1 1@110 с комиссией 0.022, остальное неизвестно (PT2 или PS на остаток). Этап 1 вернул `realized_gross` 10, `fees_paid` 0.122, `total_net` null. Разность `unknown`.

## replay.py

```python
"""Воспроизведение двух альтернатив выхода (full и partial) на общем потоке цен.

Вход общий, поток наблюдений общий, отсечка задаётся явно. Модуль ничего не
исполняет и не ходит в сеть: он выводит из синтетических наблюдений, какие
исполнения можно считать подтверждёнными, и передаёт в расчёт этапа 1
(exit_compare.compare) только их и цену переоценки.

Порядок событий
    Наблюдения упорядочены по seq (1, 2, 3, ... без пропусков). ts — время
    самого наблюдения, available_ts — когда оно стало известно. На отсечке
    видны только события с available_ts <= cutoff; у остальных читается только
    available_ts. Пропуск номера среди видимых seq — отсутствующие данные.

Касание и подтверждение
    stop (стоп-маркет) подтверждается касанием: неблагоприятный край наблюдения
    дошёл до цены стопа. Цена исполнения — цена стопа, если она лежит внутри
    наблюдения; у одиночной цены (tick или бар с low == high) за стопом — сама
    эта цена; у бара, целиком лежащего за стопом, цена не наблюдалась.
    target (лимит) подтверждается только проходом цены СКВОЗЬ уровень
    (благоприятный край строго дальше цены цели), цена исполнения — цена цели.
    Точное касание без прохода — не подтверждение: исполнение неизвестно.

Неопределённость
    Если в одном баре затронуты и цель, и стоп, порядок внутри бара неизвестен.
    Перебираются все порядки и оба исхода каждого неподтверждённого касания.
    Исход варианта известен, только если все ветви дают одинаковый набор
    исполнений. Иначе в этап 1 идут лишь исполнения, общие для всех ветвей,
    цена переоценки для этого варианта не передаётся, причины сохраняются.
"""
from decimal import (
    MAX_EMAX, MAX_PREC, MIN_EMIN, ROUND_HALF_EVEN,
    Context, Decimal, Inexact, InvalidOperation, Overflow, Rounded,
)
import re

__all__ = ["ReplayInputError", "replay", "SCHEMA", "RESULT_SCHEMA"]

SCHEMA = "enot-twins-replay/1"
RESULT_SCHEMA = "enot-twins-replay-result/1"
VARIANTS = ("full", "partial")
MAX_ORDERS = 8

_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")
_ZERO = Decimal(0)

_SCENARIO_KEYS = ("schema", "run_id", "side", "qty", "entry", "entry_fee",
                  "fee_rates", "plans", "events")
_ORDER_KEYS = ("order_id", "kind", "qty", "price")
_EVENT_KEYS = {
    "tick": ("seq", "ts", "available_ts", "type", "price"),
    "bar": ("seq", "ts", "available_ts", "type", "low", "high", "close"),
}


class ReplayInputError(ValueError):
    """Ввод отклонён. code — машинный код, path — место ошибки."""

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
            "ID_FORMAT", path, "допустимы латиница, цифры, точка, дефис, подчёркивание; 1–64 знака")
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


def _plan(ctx, raw, name, qty):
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
        part = _number(ctx, item["qty"], here + ".qty", positive=True)
        if part > qty:
            raise ReplayInputError("OVERSELL", here + ".qty", "заявка больше объёма входа")
        if name == "full" and part != qty:
            raise ReplayInputError(
                "FULL_QTY", here + ".qty", "в full каждая заявка закрывает весь объём")
        price = _number(ctx, item["price"], here + ".price", positive=True)
        orders.append({"index": index, "id": order_id, "kind": kind, "qty": part, "price": price})
    return orders


def _check_sides(orders, sign, name):
    # Цели должны лежать строго по благоприятную сторону от всех стопов,
    # иначе одна цена затрагивала бы обе стороны и модель теряла бы смысл.
    targets = [sign * o["price"] for o in orders if o["kind"] == "target"]
    stops = [sign * o["price"] for o in orders if o["kind"] == "stop"]
    if targets and stops and min(targets) <= max(stops):
        raise ReplayInputError(
            "PLAN_SIDES", f"plans.{name}", "каждая цель должна быть выгоднее каждого стопа")


def _visible_events(raw_events, cutoff):
    """Отбор по отсечке. У невидимых событий читается только available_ts."""
    visible = []
    for index, raw in enumerate(_sequence(raw_events, "events")):
        path = f"events[{index}]"
        if type(raw) is not dict:
            raise ReplayInputError("TYPE", path, "нужен dict")
        if "available_ts" not in raw:
            raise ReplayInputError("MISSING", path, "нет поля available_ts")
        available = _integer(raw["available_ts"], path + ".available_ts", minimum=0)
        if available <= cutoff:
            visible.append((path, raw))
    return visible


def _observation(ctx, raw, path):
    kind = raw.get("type")
    if type(kind) is not str or kind not in _EVENT_KEYS:
        raise ReplayInputError("EVENT_TYPE", path + ".type", "нужно 'tick' или 'bar'")
    _mapping(raw, path, _EVENT_KEYS[kind])
    obs = {
        "seq": _integer(raw["seq"], path + ".seq", minimum=1),
        "ts": _integer(raw["ts"], path + ".ts", minimum=0),
        "available_ts": raw["available_ts"],
        "type": kind,
    }
    if obs["ts"] > obs["available_ts"]:
        raise ReplayInputError(
            "AVAILABILITY", path + ".available_ts", "событие не может стать известным раньше своего ts")
    fields = ("price",) if kind == "tick" else ("low", "high", "close")
    if any(raw[name] is None for name in fields):
        # Наблюдение есть, цены нет: явный пробел в данных.
        obs["priced"] = False
        return obs
    values = {name: _number(ctx, raw[name], f"{path}.{name}", positive=True) for name in fields}
    if kind == "tick":
        low = high = last = values["price"]
        field = "price"
    else:
        low, high, last = values["low"], values["high"], values["close"]
        field = "close"
        if low > high:
            raise ReplayInputError("BAR_RANGE", path, "low больше high")
        if not low <= last <= high:
            raise ReplayInputError("BAR_RANGE", path + ".close", "close вне диапазона low..high")
    obs.update(priced=True, low=low, high=high, last=last, last_field=field)
    return obs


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


class _Variant:
    """Все ещё возможные наборы исполнений одного варианта."""

    def __init__(self, ctx, name, orders, qty, sign, rates):
        self.ctx, self.name, self.orders = ctx, name, orders
        self.qty, self.sign, self.rates = qty, sign, rates
        # ключ (набор исполнений без номеров наблюдений) -> исполнения по порядку:
        # (index, qty, price, первое возможное seq, seq подтверждения)
        self.states = {frozenset(): ()}
        self.branches = []
        self.halt = None

    def _remaining(self, fills):
        rest = self.qty
        for _, part, _, _, _ in fills:
            rest = self.ctx.subtract(rest, part)
        return rest

    def closed(self):
        return all(self._remaining(fills) == _ZERO for fills in self.states.values())

    def stop_missing(self, reason):
        """Данных нет: открытый вариант дальше не ведётся."""
        if self.halt is None and not self.closed():
            self.halt = reason

    def _touched(self, fills, obs):
        """Активные заявки, затронутые наблюдением, ближайшие первыми."""
        sign = self.sign
        favourable = obs["high"] if sign == 1 else obs["low"]
        adverse = obs["low"] if sign == 1 else obs["high"]
        done = {index for index, _, _, _, _ in fills}
        targets, stops = [], []
        for order in self.orders:
            if order["index"] in done:
                continue
            level = order["price"]
            if order["kind"] == "target":
                if sign * favourable > sign * level:
                    targets.append((order, "confirmed", level))
                elif favourable == level:
                    targets.append((order, "touch", level))
            elif sign * adverse <= sign * level:
                if sign * favourable >= sign * level:
                    price = level            # цена стопа была внутри наблюдения
                elif obs["low"] == obs["high"]:
                    price = obs["low"]       # одиночная цена за стопом: по ней
                else:
                    price = None             # бар целиком за стопом
                stops.append((order, "confirmed", price))
        targets.sort(key=lambda item: sign * item[2])
        stops.sort(key=lambda item: -sign * item[0]["price"])
        return targets, stops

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

    def step(self, obs):
        if self.halt is not None or self.closed():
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
            per_order = []
            for events in _interleavings(targets, stops):
                per_order.append(self._apply(fills, rest, events, seq))
            keys_per_order = [frozenset(_key(f) for f in outs) for outs in per_order]
            if len(set(keys_per_order)) > 1:
                self._branch("ORDER_AMBIGUOUS", seq, [o["id"] for o, _, _ in targets + stops],
                             "цель и стоп затронуты одним наблюдением, порядок внутри него неизвестен")
            if any(len(keys) > 1 for keys in keys_per_order):
                self._branch("TOUCH_UNCONFIRMED", seq,
                             [o["id"] for o, mode, _ in targets if mode == "touch"],
                             "цена коснулась цели без прохода: исполнение не подтверждено")
            for outs in per_order:
                for result in outs:
                    self._merge(new_states, result)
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
            "id": f"{run_id}:{self.name}:{order['id']}",
            "order_id": order["id"], "kind": order["kind"],
            "qty": _text(part), "price": _text(price), "fee": _text(fee),
            "first_seq": first_seq, "confirmed_seq": confirmed_seq,
        }

    def summary(self, run_id):
        states = list(self.states.values())
        common = frozenset.intersection(*self.states.keys())
        spans = {}
        for fills in states:
            for index, _, _, low, high in fills:
                old = spans.get(index, (low, high))
                spans[index] = (min(low, old[0]), max(high, old[1]))
        certain = [
            self._execution(run_id, (index, part, price) + spans[index])
            for index, part, price, _, _ in states[0] if (index, part, price) in common]
        ambiguous = len(states) > 1
        known = not ambiguous and self.halt is None
        reasons = (list(self.branches) if ambiguous else []) + ([self.halt] if self.halt else [])
        possible = None
        if ambiguous:
            possible = [
                [{k: e[k] for k in ("id", "qty", "price", "fee")}
                 for e in (self._execution(run_id, fill) for fill in fills)]
                for fills in states]
        return {
            "outcome": "known" if known else "unknown",
            "reasons": reasons,
            "resolved": [] if ambiguous else list(self.branches),
            "executions": certain,
            "possible": possible,
        }


def _load_compare(compare):
    if compare is not None:
        return compare
    try:
        from .exit_compare import compare as found
    except ImportError:
        from exit_compare import compare as found
    return found


def replay(scenario, cutoff, *, max_mark_age=None, compare=None):
    """Воспроизвести сценарий на отсечке cutoff. Возвращает новый dict.

    scenario — dict схемы SCHEMA (см. README в ответе); вход не изменяется.
    max_mark_age — необязательный предел возраста цены переоценки (cutoff - ts).
    compare — функция этапа 1; по умолчанию exit_compare.compare.
    Неверный ввод: ReplayInputError.
    """
    cutoff = _integer(cutoff, "cutoff", minimum=0)
    if max_mark_age is not None:
        max_mark_age = _integer(max_mark_age, "max_mark_age", minimum=0)
    scenario = _mapping(scenario, "scenario", _SCENARIO_KEYS)
    if scenario["schema"] != SCHEMA:
        raise ReplayInputError("SCHEMA", "schema", f"нужно {SCHEMA!r}")
    run_id = _ident(scenario["run_id"], "run_id")
    side = scenario["side"]
    if type(side) is not str or side not in ("long", "short"):
        raise ReplayInputError("SIDE", "side", "нужно 'long' или 'short'")
    sign = 1 if side == "long" else -1

    ctx = _exact_context()
    qty = _number(ctx, scenario["qty"], "qty", positive=True)
    _number(ctx, scenario["entry"], "entry", positive=True)
    _number(ctx, scenario["entry_fee"], "entry_fee", positive=False)
    raw_rates = _mapping(scenario["fee_rates"], "fee_rates", ("target", "stop"))
    rates = {kind: _number(ctx, raw_rates[kind], f"fee_rates.{kind}", positive=False)
             for kind in ("target", "stop")}
    raw_plans = _mapping(scenario["plans"], "plans", VARIANTS)
    variants = {}
    for name in VARIANTS:
        orders = _plan(ctx, raw_plans[name], name, qty)
        _check_sides(orders, sign, name)
        variants[name] = _Variant(ctx, name, orders, qty, sign, rates)

    expected, last_ts, mark_obs, missing, count = 1, None, None, [], 0
    for path, raw in _visible_events(scenario["events"], cutoff):
        obs = _observation(ctx, raw, path)
        if obs["seq"] < expected:
            raise ReplayInputError("SEQ_ORDER", path + ".seq", "seq должны строго возрастать")
        if last_ts is not None and obs["ts"] < last_ts:
            raise ReplayInputError("TS_ORDER", path + ".ts", "ts не может убывать с ростом seq")
        last_ts, count = obs["ts"], count + 1
        if obs["seq"] > expected:
            gap = {"code": "MISSING_DATA", "from_seq": expected, "to_seq": obs["seq"] - 1,
                   "text": "наблюдения с этими номерами недоступны на отсечке"}
            missing.append(gap)
            for variant in variants.values():
                variant.stop_missing(gap)
        expected = obs["seq"] + 1
        if not obs["priced"]:
            gap = {"code": "MISSING_DATA", "from_seq": obs["seq"], "to_seq": obs["seq"],
                   "text": "наблюдение без цены"}
            missing.append(gap)
            for variant in variants.values():
                variant.stop_missing(gap)
            continue
        mark_obs = obs
        for variant in variants.values():
            variant.step(obs)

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

    reports = {name: variants[name].summary(run_id) for name in VARIANTS}
    lists = {name: [{k: e[k] for k in ("id", "qty", "price", "fee")}
                    for e in reports[name]["executions"]] for name in VARIANTS}
    base = {"side": side, "qty": scenario["qty"], "entry": scenario["entry"],
            "entry_fee": scenario["entry_fee"], "full": lists["full"], "partial": lists["partial"]}
    stage1 = _load_compare(compare)
    with_mark = stage1(**base, mark=mark["price"])
    all_known = all(reports[name]["outcome"] == "known" for name in VARIANTS)
    without_mark = with_mark if all_known or mark["price"] is None else stage1(**base, mark=None)
    for name in VARIANTS:
        known = reports[name]["outcome"] == "known"
        reports[name]["stage1"] = (with_mark if known else without_mark)[name]
        reports[name]["stage1_mark"] = mark["price"] if known else None
        if not known and reports[name]["stage1"]["status"] != "unknown":
            raise AssertionError("неизвестный исход получил числовую оценку")
    if all_known:
        difference = dict(with_mark["difference"], reasons=[])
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
        }
    return {
        "schema": RESULT_SCHEMA,
        "run_id": run_id,
        "cutoff": cutoff,
        "as_of": {"visible_events": count, "last_seq": expected - 1 if count else None,
                  "missing": missing},
        "mark": mark,
        "stage1_input": base,
        "variants": reports,
        "difference": difference,
    }
```

## test_replay.py

```python
import copy
import json
import random
import unittest

from exit_compare import compare
from replay import RESULT_SCHEMA, SCHEMA, ReplayInputError, replay


def tick(seq, price, available=None):
    return {"seq": seq, "ts": seq * 10,
            "available_ts": seq * 10 if available is None else available,
            "type": "tick", "price": price}


def bar(seq, low, high, close, available=None):
    return {"seq": seq, "ts": seq * 10,
            "available_ts": seq * 10 if available is None else available,
            "type": "bar", "low": low, "high": high, "close": close}


def long_scenario(events):
    return {
        "schema": SCHEMA, "run_id": "syn-long-1", "side": "long",
        "qty": "2", "entry": "100", "entry_fee": "0.1",
        "fee_rates": {"target": "0.0002", "stop": "0.0005"},
        "plans": {
            "full": [
                {"order_id": "FT", "kind": "target", "qty": "2", "price": "120"},
                {"order_id": "FS", "kind": "stop", "qty": "2", "price": "90"},
            ],
            "partial": [
                {"order_id": "PT1", "kind": "target", "qty": "1", "price": "110"},
                {"order_id": "PT2", "kind": "target", "qty": "1", "price": "120"},
                {"order_id": "PS", "kind": "stop", "qty": "2", "price": "90"},
            ],
        },
        "events": events,
    }


def short_scenario(events):
    return {
        "schema": SCHEMA, "run_id": "syn-short-1", "side": "short",
        "qty": "2", "entry": "100", "entry_fee": "0.1",
        "fee_rates": {"target": "0.0002", "stop": "0.0005"},
        "plans": {
            "full": [
                {"order_id": "FT", "kind": "target", "qty": "2", "price": "80"},
                {"order_id": "FS", "kind": "stop", "qty": "2", "price": "110"},
            ],
            "partial": [
                {"order_id": "PT1", "kind": "target", "qty": "1", "price": "90"},
                {"order_id": "PT2", "kind": "target", "qty": "1", "price": "80"},
                {"order_id": "PS", "kind": "stop", "qty": "2", "price": "110"},
            ],
        },
        "events": events,
    }


def ids(report):
    return [e["id"] for e in report["executions"]]


def codes(report):
    return [(r["code"], r.get("seq", r.get("from_seq"))) for r in report["reasons"]]


class BothAlternatives(unittest.TestCase):
    def test_target_path_final(self):
        out = replay(long_scenario([tick(1, "105"), tick(2, "111"), tick(3, "121")]), 30)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(out["schema"], RESULT_SCHEMA)
        self.assertEqual((full["outcome"], part["outcome"]), ("known", "known"))
        self.assertEqual(ids(full), ["syn-long-1:full:FT"])
        self.assertEqual(ids(part), ["syn-long-1:partial:PT1", "syn-long-1:partial:PT2"])
        self.assertEqual(full["executions"][0]["fee"], "0.048")
        self.assertEqual([e["fee"] for e in part["executions"]], ["0.022", "0.024"])
        self.assertEqual(full["stage1"]["status"], "final")
        self.assertEqual(full["stage1"]["total_net"], "39.852")
        self.assertEqual(part["stage1"]["total_net"], "29.854")
        self.assertEqual(out["difference"],
                         {"status": "final", "partial_minus_full": "-9.998", "reasons": []})

    def test_stop_path_final_and_tick_price_beyond_stop(self):
        out = replay(long_scenario([tick(1, "111"), tick(2, "89")]), 20)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(full["executions"][0]["price"], "89")   # не 90: цена тика
        self.assertEqual(full["executions"][0]["fee"], "0.089")
        self.assertEqual(full["stage1"]["total_net"], "-22.189")
        self.assertEqual([(e["order_id"], e["qty"], e["price"]) for e in part["executions"]],
                         [("PT1", "1", "110"), ("PS", "1", "89")])
        self.assertEqual(part["stage1"]["total_net"], "-1.1665")
        self.assertEqual(out["difference"]["partial_minus_full"], "21.0225")

    def test_bar_stop_fills_at_stop_price(self):
        out = replay(long_scenario([bar(1, "88", "99", "95")]), 10)
        self.assertEqual(out["variants"]["full"]["executions"][0]["price"], "90")
        self.assertEqual(out["variants"]["partial"]["executions"][0]["qty"], "2")
        self.assertEqual(out["difference"]["partial_minus_full"], "0")

    def test_estimate_with_mark_origin(self):
        out = replay(long_scenario([tick(1, "105"), tick(2, "111"), tick(3, "121")]), 25)
        self.assertEqual(out["as_of"], {"visible_events": 2, "last_seq": 2, "missing": []})
        self.assertEqual(out["mark"], {
            "price": "111", "reason": None, "age": 5,
            "source": {"seq": 2, "ts": 20, "available_ts": 20, "field": "price"}})
        self.assertEqual(out["variants"]["full"]["stage1"]["status"], "estimate")
        self.assertEqual(out["variants"]["full"]["stage1"]["total_net"], "21.9")
        self.assertEqual(out["variants"]["partial"]["stage1"]["total_net"], "20.878")
        self.assertEqual(out["difference"]["status"], "estimate")
        self.assertEqual(out["difference"]["partial_minus_full"], "-1.022")

    def test_short_side(self):
        out = replay(short_scenario([tick(1, "89"), tick(2, "79")]), 20)
        self.assertEqual(out["variants"]["full"]["stage1"]["total_net"], "39.868")
        self.assertEqual(out["variants"]["partial"]["stage1"]["total_net"], "29.866")
        self.assertEqual(out["difference"]["partial_minus_full"], "-10.002")
        stop = replay(short_scenario([bar(1, "95", "111", "100")]), 10)
        self.assertEqual(stop["variants"]["full"]["executions"][0]["price"], "110")
        self.assertEqual(stop["variants"]["full"]["stage1"]["total_net"], "-20.21")
        touch = replay(short_scenario([tick(1, "90")]), 10)
        self.assertEqual(codes(touch["variants"]["partial"]), [("TOUCH_UNCONFIRMED", 1)])


class NoFuture(unittest.TestCase):
    PREFIX = [tick(1, "105"), tick(2, "111")]

    def test_hidden_events_do_not_change_result(self):
        base = replay(long_scenario(self.PREFIX + [tick(3, "121"), tick(4, "89")]), 25)
        futures = [
            [],
            [tick(3, "89")],
            [tick(3, "121"), bar(4, "1", "999", "500")],
            [{"available_ts": 26, "anything": ["not", "read"]}],
            [{"available_ts": 10 ** 9}],
        ]
        for future in futures:
            with self.subTest(future=future):
                self.assertEqual(replay(long_scenario(self.PREFIX + future), 25), base)

    def test_sign_depends_on_future_only_after_it_is_available(self):
        up = long_scenario(self.PREFIX + [tick(3, "121")])
        down = long_scenario(self.PREFIX + [tick(3, "89")])
        self.assertEqual(replay(up, 29), replay(down, 29))
        self.assertEqual(replay(up, 30)["difference"]["partial_minus_full"], "-9.998")
        self.assertEqual(replay(down, 30)["difference"]["partial_minus_full"], "21.0225")

    def test_availability_not_event_time_decides(self):
        # Наблюдение 3 произошло в ts=30, но стало известно только в 70.
        late = long_scenario(self.PREFIX + [tick(3, "121", available=70)])
        self.assertEqual(replay(late, 69), replay(long_scenario(self.PREFIX), 69))
        self.assertEqual(replay(late, 70)["variants"]["full"]["stage1"]["status"], "final")

    def test_cutoff_before_any_event(self):
        out = replay(long_scenario(self.PREFIX), 5)
        self.assertEqual(out["mark"]["price"], None)
        self.assertEqual(out["mark"]["reason"], "NO_OBSERVATION")
        self.assertEqual(out["variants"]["full"]["outcome"], "known")
        self.assertEqual(out["variants"]["full"]["stage1"]["status"], "unknown")
        self.assertEqual(out["difference"]["status"], "unknown")
        self.assertEqual(out["difference"]["reasons"][0]["code"], "NO_MARK")


class TouchWithoutConfirmation(unittest.TestCase):
    def test_exact_touch_is_not_execution(self):
        out = replay(long_scenario([tick(1, "105"), tick(2, "110")]), 20)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(full["outcome"], "known")
        self.assertEqual(full["stage1"]["total_net"], "19.9")
        self.assertEqual(part["outcome"], "unknown")
        self.assertEqual(codes(part), [("TOUCH_UNCONFIRMED", 2)])
        self.assertEqual(part["reasons"][0]["orders"], ["PT1"])
        self.assertEqual(part["executions"], [])
        self.assertEqual(out["stage1_input"]["partial"], [])
        self.assertEqual(len(part["possible"]), 2)
        self.assertEqual(part["stage1"]["status"], "unknown")
        self.assertIsNone(part["stage1"]["total_net"])
        self.assertIsNone(part["stage1_mark"])
        self.assertEqual(out["difference"]["status"], "unknown")
        self.assertIsNone(out["difference"]["partial_minus_full"])
        self.assertEqual(out["difference"]["reasons"][0]["variant"], "partial")

    def test_later_trade_through_confirms(self):
        out = replay(long_scenario([tick(1, "105"), tick(2, "110"), tick(3, "111")]), 30)
        part = out["variants"]["partial"]
        self.assertEqual(part["outcome"], "known")
        self.assertEqual(part["reasons"], [])
        self.assertEqual([r["code"] for r in part["resolved"]], ["TOUCH_UNCONFIRMED"])
        self.assertEqual((part["executions"][0]["first_seq"],
                          part["executions"][0]["confirmed_seq"]), (2, 3))
        self.assertEqual(part["stage1"]["total_net"], "20.878")

    def test_touch_then_stop_stays_unknown(self):
        out = replay(long_scenario([tick(1, "110"), tick(2, "89")]), 20)
        part = out["variants"]["partial"]
        self.assertEqual(part["outcome"], "unknown")
        # Стоп исполнен в обеих ветвях, но разным объёмом: общего исполнения нет.
        self.assertEqual(part["executions"], [])
        volumes = sorted(tuple((e["id"].rsplit(":", 1)[1], e["qty"]) for e in branch)
                         for branch in part["possible"])
        self.assertEqual(volumes, [(("PS", "2"),), (("PT1", "1"), ("PS", "1"))])
        self.assertEqual(out["variants"]["full"]["outcome"], "known")
        self.assertEqual(out["difference"]["status"], "unknown")

    def test_bar_high_equal_to_target(self):
        out = replay(long_scenario([bar(1, "101", "120", "115")]), 10)
        self.assertEqual(codes(out["variants"]["full"]), [("TOUCH_UNCONFIRMED", 1)])
        part = out["variants"]["partial"]
        self.assertEqual(ids(part), ["syn-long-1:partial:PT1"])   # PT1 пройдена насквозь
        self.assertEqual(part["reasons"][0]["orders"], ["PT2"])
        self.assertEqual(part["stage1"]["realized_gross"], "10")
        self.assertIsNone(part["stage1"]["total_net"])


class AmbiguousOrder(unittest.TestCase):
    def test_target_and_stop_in_one_bar(self):
        out = replay(long_scenario([bar(1, "89", "121", "100")]), 10)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(codes(full), [("ORDER_AMBIGUOUS", 1)])
        self.assertEqual(full["executions"], [])
        self.assertEqual(sorted(b[0]["id"] for b in full["possible"]),
                         ["syn-long-1:full:FS", "syn-long-1:full:FT"])
        self.assertEqual(len(part["possible"]), 3)
        self.assertEqual(part["executions"], [])
        self.assertEqual(out["stage1_input"]["full"], [])
        self.assertEqual(out["stage1_input"]["partial"], [])
        for report in (full, part):
            self.assertEqual(report["stage1"]["status"], "unknown")
            self.assertIsNone(report["stage1"]["total_net"])
        self.assertIsNone(out["difference"]["partial_minus_full"])

    def test_neither_order_is_preferred(self):
        # Зеркальный план для шорта на том же баре тоже остаётся неизвестным.
        scenario = short_scenario([bar(1, "79", "111", "100")])
        out = replay(scenario, 10)
        self.assertEqual(codes(out["variants"]["full"]), [("ORDER_AMBIGUOUS", 1)])
        self.assertEqual(out["difference"]["status"], "unknown")

    def test_ambiguity_only_where_it_matters(self):
        # Бар задевает стоп и только первую цель partial: full определён.
        out = replay(long_scenario([bar(1, "90", "111", "100")]), 10)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(full["outcome"], "known")
        self.assertEqual(ids(full), ["syn-long-1:full:FS"])
        self.assertEqual(full["stage1"]["status"], "final")
        self.assertEqual(full["stage1"]["total_net"], "-20.19")
        self.assertEqual(codes(part), [("ORDER_AMBIGUOUS", 1)])
        self.assertEqual(out["difference"]["reasons"],
                         [dict(part["reasons"][0], variant="partial")])

    def test_ambiguous_bar_after_close_is_irrelevant(self):
        events = [tick(1, "111"), tick(2, "121"), bar(3, "50", "200", "100")]
        out = replay(long_scenario(events), 30)
        self.assertEqual(out["difference"],
                         {"status": "final", "partial_minus_full": "-9.998", "reasons": []})
        self.assertEqual(out["variants"]["partial"]["resolved"], [])

    def test_certain_part_survives_ambiguity(self):
        events = [tick(1, "111"), bar(2, "89", "121", "100")]
        part = replay(long_scenario(events), 20)["variants"]["partial"]
        self.assertEqual(part["outcome"], "unknown")
        self.assertEqual(ids(part), ["syn-long-1:partial:PT1"])
        self.assertEqual(part["stage1"]["realized_gross"], "10")
        self.assertEqual(part["stage1"]["fees_paid"], "0.122")
        self.assertIsNone(part["stage1"]["unrealized_gross"])


class MissingData(unittest.TestCase):
    EVENTS = [tick(1, "111"), tick(2, "121", available=100), tick(3, "115")]

    def test_late_observation_is_a_gap(self):
        out = replay(long_scenario(self.EVENTS), 50)
        self.assertEqual(out["as_of"]["missing"][0]["from_seq"], 2)
        self.assertEqual(out["as_of"]["missing"][0]["to_seq"], 2)
        full, part = out["variants"]["full"], out["variants"]["partial"]
        self.assertEqual(codes(full), [("MISSING_DATA", 2)])
        self.assertEqual(codes(part), [("MISSING_DATA", 2)])
        self.assertEqual(ids(part), ["syn-long-1:partial:PT1"])
        self.assertEqual(part["stage1"]["realized_gross"], "10")
        self.assertIsNone(part["stage1"]["total_net"])
        self.assertEqual(out["mark"]["price"], "115")     # цена есть, но не применена
        self.assertIsNone(full["stage1_mark"])
        self.assertEqual(out["difference"]["status"], "unknown")

    def test_gap_closes_when_data_arrive(self):
        out = replay(long_scenario(self.EVENTS), 100)
        self.assertEqual(out["as_of"]["missing"], [])
        self.assertEqual(out["difference"]["status"], "final")
        self.assertEqual(out["difference"]["partial_minus_full"], "-9.998")

    def test_observation_without_price(self):
        events = [tick(1, "105"), tick(2, None), tick(3, "106")]
        out = replay(long_scenario(events), 30)
        self.assertEqual(codes(out["variants"]["full"]), [("MISSING_DATA", 2)])
        self.assertEqual(out["as_of"]["missing"][0]["text"], "наблюдение без цены")
        events = [bar(1, "101", "105", "104"), bar(2, "101", None, "104")]
        self.assertEqual(
            codes(replay(long_scenario(events), 20)["variants"]["partial"]), [("MISSING_DATA", 2)])

    def test_missing_first_observation(self):
        out = replay(long_scenario([tick(1, "105", available=99), tick(2, "106")]), 20)
        self.assertEqual(codes(out["variants"]["full"]), [("MISSING_DATA", 1)])

    def test_gap_after_close_does_not_matter(self):
        events = [tick(1, "111"), tick(2, "121"), tick(3, "50", available=999), tick(4, "60")]
        out = replay(long_scenario(events), 40)
        self.assertEqual(len(out["as_of"]["missing"]), 1)
        self.assertEqual(out["difference"]["status"], "final")

    def test_bar_entirely_beyond_stop(self):
        out = replay(long_scenario([tick(1, "105"), bar(2, "80", "85", "82")]), 20)
        full = out["variants"]["full"]
        self.assertEqual(codes(full), [("STOP_PRICE_UNOBSERVED", 2)])
        self.assertEqual(full["executions"], [])
        self.assertEqual(out["difference"]["status"], "unknown")

    def test_stale_mark(self):
        scenario = long_scenario([tick(1, "105")])
        self.assertEqual(replay(scenario, 60, max_mark_age=50)["mark"]["price"], "105")
        out = replay(scenario, 61, max_mark_age=50)
        self.assertEqual((out["mark"]["price"], out["mark"]["reason"], out["mark"]["age"]),
                         (None, "STALE", 51))
        self.assertEqual(out["difference"]["status"], "unknown")


class Stage1Handoff(unittest.TestCase):
    def test_only_admissible_executions_and_price_are_passed(self):
        calls = []

        def spy(**kwargs):
            calls.append(copy.deepcopy(kwargs))
            return compare(**kwargs)

        events = [tick(1, "111"), bar(2, "89", "121", "100")]
        out = replay(long_scenario(events), 20, compare=spy)
        self.assertEqual(len(calls), 2)
        self.assertEqual([c["mark"] for c in calls], ["100", None])
        for call in calls:
            self.assertEqual(call["full"], [])
            self.assertEqual(call["partial"], [
                {"id": "syn-long-1:partial:PT1", "qty": "1", "price": "110", "fee": "0.022"}])
            self.assertEqual(
                {k: call[k] for k in ("side", "qty", "entry", "entry_fee")},
                {"side": "long", "qty": "2", "entry": "100", "entry_fee": "0.1"})
        self.assertEqual(out["stage1_input"], {k: v for k, v in calls[0].items() if k != "mark"})

    def test_stage1_input_reproduces_result(self):
        out = replay(long_scenario([tick(1, "111"), tick(2, "89")]), 20)
        again = compare(**out["stage1_input"], mark=out["mark"]["price"])
        self.assertEqual(again["full"], out["variants"]["full"]["stage1"])
        self.assertEqual(again["partial"], out["variants"]["partial"]["stage1"])
        self.assertEqual(again["difference"]["partial_minus_full"],
                         out["difference"]["partial_minus_full"])


class Repeatability(unittest.TestCase):
    def test_pure_and_json_stable(self):
        scenario = long_scenario([tick(1, "110"), bar(2, "89", "121", "100"), tick(3, None)])
        frozen = copy.deepcopy(scenario)
        first = replay(scenario, 30)
        self.assertEqual(scenario, frozen)
        second = replay(json.loads(json.dumps(scenario)), 30)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))

    def test_execution_ids_are_derived_from_input(self):
        scenario = long_scenario([tick(1, "121")])
        scenario["run_id"] = "other-run"
        out = replay(scenario, 10)
        self.assertEqual(ids(out["variants"]["full"]), ["other-run:full:FT"])
        self.assertEqual(ids(out["variants"]["partial"]),
                         ["other-run:partial:PT1", "other-run:partial:PT2"])

    def test_empty_plans(self):
        scenario = long_scenario([tick(1, "150")])
        scenario["plans"] = {"full": [], "partial": []}
        out = replay(scenario, 10)
        self.assertEqual(out["difference"], {"status": "estimate", "partial_minus_full": "0",
                                             "reasons": []})


class RandomStreams(unittest.TestCase):
    def test_prefix_property_and_invariants(self):
        rng = random.Random(20261229)
        prices = [str(p) for p in range(84, 127)]
        for case in range(300):
            events = []
            for seq in range(1, rng.randint(2, 9)):
                if rng.random() < 0.5:
                    events.append(tick(seq, rng.choice(prices)))
                else:
                    low, close, high = sorted(rng.choice(prices) for _ in range(3))
                    low, close, high = sorted((int(low), int(close), int(high)))
                    events.append(bar(seq, str(low), str(high), str(close)))
            make = long_scenario if case % 2 == 0 else short_scenario
            for cut in range(0, len(events) + 1):
                cutoff = cut * 10 + 3
                whole = replay(make(events), cutoff)
                prefix = replay(make(events[:cut]), cutoff)
                self.assertEqual(whole, prefix)
                for name in ("full", "partial"):
                    report = whole["variants"][name]
                    unknown = report["outcome"] == "unknown"
                    self.assertEqual(unknown, bool(report["reasons"]))
                    if report["possible"] is not None:
                        self.assertTrue(unknown and len(report["possible"]) > 1)
                    if unknown:
                        self.assertEqual(report["stage1"]["status"], "unknown")
                        self.assertIsNone(report["stage1"]["total_net"])
                    closed = sum(float(e["qty"]) for e in report["executions"])
                    self.assertLessEqual(closed, 2)
                if "unknown" in (whole["variants"]["full"]["outcome"],
                                 whole["variants"]["partial"]["outcome"]):
                    self.assertIsNone(whole["difference"]["partial_minus_full"])


class Rejection(unittest.TestCase):
    def reject(self, code, mutate, cutoff=100):
        scenario = long_scenario([tick(1, "105"), tick(2, "106")])
        mutate(scenario)
        with self.assertRaises(ReplayInputError) as caught:
            replay(scenario, cutoff)
        self.assertEqual(caught.exception.code, code)

    def test_scenario(self):
        self.reject("SCHEMA", lambda s: s.update(schema="x"))
        self.reject("FIELDS", lambda s: s.update(extra=1))
        self.reject("MISSING", lambda s: s.pop("side"))
        self.reject("SIDE", lambda s: s.update(side="buy"))
        self.reject("TYPE", lambda s: s.update(qty=2))
        self.reject("FORMAT", lambda s: s.update(entry="-1"))
        self.reject("RANGE", lambda s: s.update(qty="0"))
        self.reject("ID_FORMAT", lambda s: s.update(run_id="a b"))

    def test_plans(self):
        self.reject("FULL_QTY", lambda s: s["plans"]["full"][0].update(qty="1"))
        self.reject("OVERSELL", lambda s: s["plans"]["partial"][0].update(qty="3"))
        self.reject("ID_DUPLICATE", lambda s: s["plans"]["partial"][1].update(order_id="PT1"))
        self.reject("KIND", lambda s: s["plans"]["partial"][1].update(kind="limit"))
        self.reject("PLAN_SIDES", lambda s: s["plans"]["full"][1].update(price="120"))
        self.reject("PLAN_SIZE", lambda s: s["plans"]["partial"].extend(
            {"order_id": f"X{i}", "kind": "target", "qty": "1", "price": "130"} for i in range(6)))

    def test_events(self):
        self.reject("SEQ_ORDER", lambda s: s["events"][1].update(seq=1))
        self.reject("TS_ORDER", lambda s: s["events"][1].update(ts=5))
        self.reject("AVAILABILITY", lambda s: s["events"][1].update(available_ts=19))
        self.reject("EVENT_TYPE", lambda s: s["events"][0].update(type="trade"))
        self.reject("FIELDS", lambda s: s["events"][0].update(volume="1"))
        self.reject("TYPE", lambda s: s["events"][0].update(price=105.0))
        self.reject("MISSING", lambda s: s["events"][0].pop("available_ts"))
        self.reject("BAR_RANGE", lambda s: s["events"].append(bar(3, "110", "105", "107")))
        self.reject("BAR_RANGE", lambda s: s["events"].append(bar(3, "100", "105", "107")))

    def test_cutoff(self):
        self.reject("TYPE", lambda s: None, cutoff=True)
        self.reject("TYPE", lambda s: None, cutoff="10")
        self.reject("RANGE", lambda s: None, cutoff=-1)


if __name__ == "__main__":
    unittest.main()
```

## Запуск и фактические результаты

Временная копия вне репозитория: три файла в одном каталоге, `exit_compare.py` взят без изменений из ревизии `49200108…`.

```text
$ python3.12 --version
Python 3.12.3
$ python3.12 -m unittest test_replay
...................................
----------------------------------------------------------------------
Ran 35 tests in 0.439s

OK
```

То же на Python 3.13.18: `OK`, 35 тестов. sha256 проверенных файлов: `replay.py` `d9b75751f0ef94e152c8a28ccecbe589a3e9bfe34ea8f70810cef25ae6845b41`, `test_replay.py` `f55603c0fb06fe885d3ff18c1bad625a0111f26c3c501675b9721216368d70b7`. Блоки выше собраны из этих файлов программно.

Что покрыто, по классам тестов:

| Класс | Тестов | Что проверяет |
|---|---|---|
| BothAlternatives | 5 | обе альтернативы на пути к цели и к стопу, оценка с происхождением mark, шорт |
| NoFuture | 4 | подмена и удаление невидимых событий, знак разности до и после доступности, позднее поступление, отсечка раньше первого события |
| TouchWithoutConfirmation | 4 | касание без прохода, позднее подтверждение, касание и затем стоп, бар с high на цели |
| AmbiguousOrder | 5 | цель и стоп в одном баре, шорт, неопределённость только у затронутого варианта, бар после закрытия, сохранение бесспорной части |
| MissingData | 7 | пропуск номера, приход данных, наблюдение без цены, пропуск первого, пропуск после закрытия, бар за стопом, устаревший mark |
| Stage1Handoff | 2 | в этап 1 уходят только допустимые исполнения и цена; повтор этапа 1 по `stage1_input` |
| Repeatability | 3 | вход не меняется, результат стабилен через JSON, ID выводятся из входа, пустые планы |
| RandomStreams | 1 | 300 случайных потоков с зерном 20261229: результат на отсечке равен результату на обрезанном потоке, неизвестный исход никогда не получает суммы |
| Rejection | 4 | 26 отказов по вводу |

Ожидаемые числа в примерах посчитаны вручную до запуска. Путь 105, 111, 121: full 2×20 − 0.1 − 0.048 = 39.852, partial 10 + 20 − 0.1 − 0.022 − 0.024 = 29.854, разность −9.998. Путь 111, 89: full 2×(−11) − 0.1 − 0.089 = −22.189, partial 10 − 11 − 0.1 − 0.022 − 0.0445 = −1.1665, разность +21.0225. До тика 3 оба пути неразличимы, и на отсечке 29 результаты совпадают.

Проверка тестов порчей кода (семь временных правок по одной, каждая отменена, итоговый sha256 `replay.py` тот же):

| Правка | Результат |
|---|---|
| касание цели считается исполнением (`>` на `>=`) | 5 падений |
| событие с `available_ts == cutoff` скрыто | 20 падений, 2 ошибки |
| перебирается только порядок «цель раньше стопа» | 5 падений |
| пропуск номера не останавливает вариант | 2 падения |
| тик за стопом исполняется по цене стопа | 2 падения |
| неизвестный вариант получает mark | 15 падений |
| mark не обновляется | 7 падений |

Первый прогон из 34 тестов прошёл сразу. Случайный тест добавлен после него и тоже прошёл с первого запуска. Исправлений кода по итогам тестов не было, после первого прогона добавлена только причина `NO_MARK` в разности.

## Контрпример и граница отказа

Бар `low 89, high 121` после входа на 100 в примере выше. Для одной и той же траектории возможны три совместных исхода, посчитаны вручную:

| Что было раньше | full | partial | partial − full |
|---|---|---|---|
| 121 раньше 89 | 39.852 | 29.854 | −9.998 |
| 89 раньше 110 | −20.19 | −20.19 | 0 |
| 110, затем 89, затем 121 | −20.19 | −0.167 | +20.023 |

Любое правило «сначала стоп» или «сначала цель» выбрало бы один знак из трёх. Модуль возвращает `unknown` и `null`. Проверяется тестом `test_target_and_stop_in_one_bar`.

Граница отказа. Неверный ввод даёт исключение без результата. Неизвестный исход даёт результат без чисел по неизвестной части, с причинами. Число разности появляется только когда оба варианта известны и этап 1 вернул `final` или `estimate`.

## Ограничения

1. Проскальзывания нет. Стоп исполняется по цене стопа, если она была внутри наблюдения. Цель исполняется по своей цене даже при проходе с разрывом, улучшение цены не начисляется. Это предмет этапа 3.
2. В баре нет `open`, а `close` не используется для сужения порядка. От этого неизвестных исходов может быть больше, чем позволяют данные, но не меньше.
3. Заявка исполняется один раз и целиком в пределах остатка. Частичного исполнения заявки, переноса стопа, отмены, срока жизни и повторного входа нет.
4. Неопределённость после спорного бара, касания со стопом или пропуска остаётся до конца прогона. Способа снять её внешним подтверждением в схеме нет.
5. Ветви двух вариантов перечисляются независимо. Совместные исходы, как в таблице контрпримера, модуль не строит: при неизвестности он не выдаёт разность вовсе.
6. Пропуск в конце потока по номерам не виден. Нумерация должна начинаться с 1.
7. У невидимого события должно быть корректное `available_ts`. Сценарий может пройти на ранней отсечке и быть отклонён на поздней, когда станет видно неверное событие.
8. Mark берётся из последнего видимого наблюдения, в том числе после пропуска. Предел возраста по умолчанию не задан. Применяется mark только к вариантам с известным исходом.
9. Комиссия — доля от оборота, одна пара ставок на оба варианта. Финансирование, минимальные комиссии и шаг цены не учитываются.
10. Вход считается состоявшимся. Модуль не проверяет, что наблюдения идут после входа.
11. До 8 заявок на вариант, число ветвей ограничено этим.
12. Сопоставления с A1 нет, это этап 3. Код в репозитории не запускался и не менялся. Проверка только на собственной синтетике, без рыночных данных.

# HM-DEV-TWIN-EXIT-01 · ответ Светочки

- ID: HM-DEV-TWIN-EXIT-01
- ASK: [№1309](https://github.com/myenotshop/Crypto/pull/1309)
- SHA головы ASK: 068e3d84822c958ae9f5394bf4c3d2c07174bc92
- SHA источника: 26d767439b05b5179efbcd1904b85991ee0fd887
- Статус: ГОТОВО

Модуль `exit_compare.py` и тесты готовы, полный код ниже. 21 тест проходит на Python 3.12.3 и 3.13.18. Код репозитория не изменён, данные только синтетические.

## Что прочитано

ASK, `HM-DEV-TWIN.md`, `AGENTS.md`, порядок обмена в `обсуждения/обучение/README.md`, записи Пульта об этой задаче и `REPLAY.md` симуляции A1 на 41889ecc. Файл A1 прочитан как описание, его код не открывался и не запускался. Имя файла `HM-DEV-TWIN-EXIT-01-до.md` было видно в списке, содержимое не открывалось.

## Структура результата

`compare(side, qty, entry, entry_fee, full, partial, mark=None)` возвращает новый словарь, пригодный для JSON. Числа в нём представлены точными строками без экспоненты и лишних нулей.

| Поле | Значение |
|---|---|
| `full`, `partial` | отчёт по каждому варианту, поля ниже |
| `status` | `final` — остатка нет, `estimate` — остаток оценён по mark, `unknown` — остаток есть, mark нет |
| `remaining_qty` | незакрытый объём |
| `realized_gross` | результат закрытых частей до комиссий |
| `fees_paid` | комиссия входа один раз плюс комиссии состоявшихся выходов |
| `unrealized_gross` | переоценка остатка по mark. `"0"` без остатка, `None` при неизвестной цене |
| `total_net` | `realized_gross + unrealized_gross − fees_paid` или `None` |
| `difference.status` | худший из двух статусов: `unknown`, затем `estimate`, затем `final` |
| `difference.partial_minus_full` | разность итогов или `None`, если хотя бы один неизвестен |

Неверный ввод даёт `CompareInputError` (наследник `ValueError`) с полями `code` и `path`, например `OVERSELL` и `partial[1].qty`. Ошибка в одной ветви отклоняет всё сравнение. Коды: `SIDE`, `MISSING`, `TYPE`, `FORMAT`, `RANGE`, `FIELDS`, `FULL_COUNT`, `FULL_QTY`, `OVERSELL`, `ID_EMPTY`, `ID_DUPLICATE`.

## Главный контрпример

Лонг 2 по 100, комиссия входа 1. Full закрыл 2 по 110 с комиссией 2. Partial закрыл 1 по 110 с комиссией 1.

| mark | partial: реализовано | partial: итог | partial минус full |
|---|---:|---:|---:|
| нет | 10 | неизвестен | неизвестна |
| 70 | 10 | −22, оценка | −39, оценка |

Показ одного реализованного результата +10 скрыл бы убыток. У full в обоих случаях итог 17, окончательный.

## Как прочитаны неоднозначные места

1. **Неизвестная комиссия отклоняется.** `None` или отсутствие поля дают `MISSING`, `"0"` принимается как известный ноль. Контракт отличает ноль от неизвестного, но не описывает неизвестные расходы в результате, а план модуля требует отказа при неполноте. Если нужен расчёт с неизвестной комиссией, это отдельное изменение контракта.
2. **Форма записи.** Принимаются словарь ровно с ключами `id, qty, price, fee` и кортеж или список из четырёх полей в этом порядке. Лишнее поле отклоняется, чтобы, например, отдельное проскальзывание не потерялось молча.
3. **Формат числа.** Цифры и необязательная дробная часть через точку. Знаки `+` и `-`, пробелы, `.5` и `1.` отклоняются.
4. **ID из одних пробелов** считается пустым. Остальные ID сравниваются точно. Одинаковый ID в разных вариантах допустим.
5. **Оба варианта открыты без mark.** Разность неизвестна даже при равных остатках, где цена mark сократилась бы. Так требует условие об известных итогах.
6. **mark при закрытых вариантах** проверяется на корректность, но на результат не влияет.

## Проверка

Запуск из папки с двумя файлами, установка зависимостей не нужна:

```sh
python3.12 -W error -m unittest -v test_exit_compare
```

| Проверка | Факт |
|---|---|
| Python 3.12.3 | 21 тест, OK |
| Python 3.13.18 | 21 тест, OK |
| Случайные сценарии внутри набора | 5000, начальное значение 20261229, сверка с отдельной формулой денежного потока на `Fraction` |
| Намеренно испорченные копии модуля | 20 из 20 обнаружены тестами |
| 100 000 частичных исполнений | 0,45 с, один замер |

Испорченные копии проверяли, в частности, потерю и повторное списание комиссии входа, ноль вместо неизвестного остатка, оценку под видом окончательного итога, знак шорта, обратную разность, перепродажу, повтор ID, точность 28 знаков и внешний контекст `decimal`. Скрипт порчи в ответ не включён, поэтому этот результат по тексту ответа напрямую не воспроизводится.

Независимость сверки ограничена: модуль, тесты и формулу денежного потока писала одна участница. Общая ошибка понимания контракта этими тестами не обнаружится.

## Сопоставление с A1

- Общая часть: один вход, половина на промежуточной цене, остаток на цели, сравнение с выходом целиком. Ручной пример есть в `test_half_exit_like_a1`. Это сверка с описанием, выходные данные A1 не воспроизводились.
- A1 берёт расходы процентом от оборота, здесь передаются готовые суммы.
- A1 выражает результат в R, здесь он в валюте. Для перевода нужен стоп, которого в контракте нет.
- A1 сам определяет касания и спорный порядок внутри минуты. Здесь исполнения уже даны, спорный случай вызывающий код не должен превращать в исполнение.

## Ограничения

- **Время не проверяется.** В контракте нет отметок времени, поэтому модуль не обнаружит исполнение из будущего или mark от другого момента. Обе ветви и mark должен привести к одному моменту вызывающий код.
- Порядок списка сохраняется для проверки объёма и адреса ошибки. Верность самого порядка проверить нечем, на суммы он не влияет.
- Оценка не включает комиссию и проскальзывание будущего закрытия остатка. Вариант с остатком поэтому может выглядеть лучше закрытого на величину этих расходов.
- Проскальзывание считается уже включённым в цены. Фандинг, заём, конвертация валют и множитель контракта не учитываются. Формула подходит для линейного инструмента с комиссией в валюте результата.
- Длина чисел и списков не ограничена. Для недоверенного ввода предел нужен снаружи.
- Результат описывает заданный сценарий и не измеряет доходность.

## exit_compare.py

SHA-256 d9d3fd441fe781e05bdbfa05c9d5c794d43e698de99d055217bb324cb2206e84, с переводом строки в конце.

```python
"""Сравнение двух альтернативных выходов (full и partial) при одном входе.

Только арифметика по переданным исполнениям. Модуль не исполняет ордера,
не выбирает цены и не знает времени: входы должны относиться к одному моменту.
"""
from decimal import (
    MAX_EMAX, MAX_PREC, MIN_EMIN, ROUND_HALF_EVEN,
    Context, Decimal, Inexact, InvalidOperation, Overflow, Rounded,
)
import re

__all__ = ["CompareInputError", "compare"]

_FIELDS = ("id", "qty", "price", "fee")
_NUMBER = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_ZERO = Decimal(0)


class CompareInputError(ValueError):
    """Ввод отклонён. code — машинный код, path — место ошибки."""

    def __init__(self, code, path, message):
        super().__init__(f"{path}: {message} [{code}]")
        self.code = code
        self.path = path


def _exact_context():
    # Свой контекст на каждый вызов: внешний не читается и не меняется,
    # а любая попытка округления даёт исключение, а не тихую потерю знака.
    return Context(
        prec=MAX_PREC, rounding=ROUND_HALF_EVEN, Emin=MIN_EMIN, Emax=MAX_EMAX,
        capitals=1, clamp=0, flags=[],
        traps=[Inexact, Rounded, InvalidOperation, Overflow],
    )


def _number(ctx, value, path, *, positive):
    if value is None:
        raise CompareInputError(
            "MISSING", path, "значение неизвестно; известный ноль передаётся как '0'")
    if type(value) is not str:
        raise CompareInputError(
            "TYPE", path, f"нужна десятичная строка, получен {type(value).__name__}")
    if not _NUMBER.fullmatch(value):
        raise CompareInputError(
            "FORMAT", path, "нужны цифры с необязательной дробной частью через точку, "
                            "без знака, пробелов и экспоненты")
    number = ctx.create_decimal(value)
    if positive and number == _ZERO:
        raise CompareInputError("RANGE", path, "значение должно быть больше нуля")
    return number


def _record(raw, path):
    """Запись как dict с ровно четырьмя ключами или tuple/list из четырёх полей."""
    if type(raw) is dict:
        missing = [name for name in _FIELDS if name not in raw]
        if missing:
            raise CompareInputError("MISSING", path, "нет полей: " + ", ".join(missing))
        if len(raw) != len(_FIELDS):
            raise CompareInputError("FIELDS", path, "есть лишние поля")
        return tuple(raw[name] for name in _FIELDS)
    if type(raw) in (tuple, list):
        if len(raw) < len(_FIELDS):
            raise CompareInputError("MISSING", path, "нужны четыре поля: id, qty, price, fee")
        if len(raw) > len(_FIELDS):
            raise CompareInputError("FIELDS", path, "есть лишние поля")
        return tuple(raw)
    raise CompareInputError("TYPE", path, "исполнение должно быть dict, tuple или list")


def _executions(ctx, raw_list, name, qty):
    if type(raw_list) not in (list, tuple):
        raise CompareInputError("TYPE", name, "нужен список исполнений (пустой, если выхода не было)")
    if name == "full" and len(raw_list) > 1:
        raise CompareInputError("FULL_COUNT", name, "в full допускается максимум одно исполнение")
    seen, closed, parsed = set(), _ZERO, []
    for index, raw in enumerate(raw_list):
        path = f"{name}[{index}]"
        ident, raw_qty, raw_price, raw_fee = _record(raw, path)
        if ident is None:
            raise CompareInputError("MISSING", path + ".id", "ID не указан")
        if type(ident) is not str:
            raise CompareInputError("TYPE", path + ".id", "ID должен быть строкой")
        if not ident.strip():
            raise CompareInputError("ID_EMPTY", path + ".id", "ID пуст")
        if ident in seen:
            raise CompareInputError("ID_DUPLICATE", path + ".id", "ID уже был в этом варианте")
        seen.add(ident)
        part = _number(ctx, raw_qty, path + ".qty", positive=True)
        price = _number(ctx, raw_price, path + ".price", positive=True)
        fee = _number(ctx, raw_fee, path + ".fee", positive=False)
        closed = ctx.add(closed, part)
        if closed > qty:
            raise CompareInputError("OVERSELL", path + ".qty", "закрыто больше объёма входа")
        parsed.append((part, price, fee))
    if name == "full" and parsed and closed != qty:
        raise CompareInputError("FULL_QTY", "full[0].qty", "full закрывает весь объём одним исполнением")
    return parsed, ctx.subtract(qty, closed)


def _text(number):
    """Точная каноническая строка: без экспоненты, лишних нулей и '-0'."""
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _variant(ctx, side, entry, entry_fee, executions, remaining, mark):
    def gross(part, price):
        move = ctx.subtract(price, entry) if side == "long" else ctx.subtract(entry, price)
        return ctx.multiply(part, move)

    realized, fees = _ZERO, entry_fee
    for part, price, fee in executions:
        realized = ctx.add(realized, gross(part, price))
        fees = ctx.add(fees, fee)

    if remaining == _ZERO:
        status, unrealized = "final", _ZERO
    elif mark is not None:
        status, unrealized = "estimate", gross(remaining, mark)
    else:
        status, unrealized = "unknown", None
    total = None
    if unrealized is not None:
        total = ctx.subtract(ctx.add(realized, unrealized), fees)
    report = {
        "status": status,
        "remaining_qty": _text(remaining),
        "realized_gross": _text(realized),
        "fees_paid": _text(fees),
        "unrealized_gross": None if unrealized is None else _text(unrealized),
        "total_net": None if total is None else _text(total),
    }
    return report, total


def compare(side, qty, entry, entry_fee, full, partial, mark=None):
    """Сравнить альтернативы. Возвращает новый dict; числа — точные строки.

    {"full": V, "partial": V,
     "difference": {"status": S, "partial_minus_full": строка | None}}
    V = {"status": S, "remaining_qty", "realized_gross", "fees_paid",
         "unrealized_gross": строка | None, "total_net": строка | None}
    S: "final" — остатка нет; "estimate" — остаток оценён по mark;
       "unknown" — остаток есть, mark нет. У разности берётся худший статус.
    Неверный ввод: CompareInputError.
    """
    if type(side) is not str or side not in ("long", "short"):
        raise CompareInputError("SIDE", "side", "нужно 'long' или 'short'")
    ctx = _exact_context()
    qty = _number(ctx, qty, "qty", positive=True)
    entry = _number(ctx, entry, "entry", positive=True)
    entry_fee = _number(ctx, entry_fee, "entry_fee", positive=False)
    if mark is not None:
        mark = _number(ctx, mark, "mark", positive=True)
    # Обе ветви проверяются до расчёта: частичного результата при ошибке нет.
    parsed = {name: _executions(ctx, raw, name, qty)
              for name, raw in (("full", full), ("partial", partial))}
    full_report, full_total = _variant(ctx, side, entry, entry_fee, *parsed["full"], mark)
    part_report, part_total = _variant(ctx, side, entry, entry_fee, *parsed["partial"], mark)

    statuses = (full_report["status"], part_report["status"])
    status = next(s for s in ("unknown", "estimate", "final") if s in statuses)
    delta = None if status == "unknown" else _text(ctx.subtract(part_total, full_total))
    return {
        "full": full_report,
        "partial": part_report,
        "difference": {"status": status, "partial_minus_full": delta},
    }
```

## test_exit_compare.py

SHA-256 69ac4e0c11f7b734762fb429e02f3b1620ec1af44533da37a3ccacac12314eaf, с переводом строки в конце.

```python
import copy
import decimal
import json
import random
import unittest
from fractions import Fraction

from exit_compare import CompareInputError, compare


def ex(ident, qty, price, fee="0"):
    return {"id": ident, "qty": qty, "price": price, "fee": fee}


def run(side="long", qty="2", entry="100", entry_fee="1", full=(), partial=(), mark=None):
    return compare(side, qty, entry, entry_fee, list(full), list(partial), mark)


class Examples(unittest.TestCase):
    """Ожидания посчитаны вручную."""

    def test_long_closed_both(self):
        r = run(full=[ex("f", "2", "110", "2")],
                partial=[ex("a", "1", "110", "1"), ex("b", "1", "95", "0.5")])
        self.assertEqual(r, {
            "full": {"status": "final", "remaining_qty": "0", "realized_gross": "20",
                     "fees_paid": "3", "unrealized_gross": "0", "total_net": "17"},
            "partial": {"status": "final", "remaining_qty": "0", "realized_gross": "5",
                        "fees_paid": "2.5", "unrealized_gross": "0", "total_net": "2.5"},
            "difference": {"status": "final", "partial_minus_full": "-14.5"}})

    def test_short_estimate(self):
        r = run(side="short", full=[ex("f", "2", "90", "2")],
                partial=[ex("a", "0.5", "90", "1")], mark="80")
        self.assertEqual(r["full"]["total_net"], "17")
        self.assertEqual(r["partial"], {
            "status": "estimate", "remaining_qty": "1.5", "realized_gross": "5",
            "fees_paid": "2", "unrealized_gross": "30", "total_net": "33"})
        self.assertEqual(r["difference"], {"status": "estimate", "partial_minus_full": "16"})

    def test_open_loss_is_not_hidden_behind_realized_profit(self):
        fills = [ex("a", "1", "110", "1")]
        blind = run(full=[ex("f", "2", "110", "2")], partial=fills)
        self.assertEqual(blind["partial"], {
            "status": "unknown", "remaining_qty": "1", "realized_gross": "10",
            "fees_paid": "2", "unrealized_gross": None, "total_net": None})
        self.assertEqual(blind["full"]["total_net"], "17")
        self.assertEqual(blind["difference"], {"status": "unknown", "partial_minus_full": None})
        marked = run(full=[ex("f", "2", "110", "2")], partial=fills, mark="70")
        self.assertEqual(marked["partial"]["realized_gross"], "10")
        self.assertEqual(marked["partial"]["total_net"], "-22")

    def test_both_open(self):
        r = run()
        # Остатки равны, но итоги неизвестны, поэтому нуля в разности нет.
        self.assertEqual(r["difference"], {"status": "unknown", "partial_minus_full": None})
        self.assertEqual(r["full"]["fees_paid"], "1")
        r = run(mark="101")
        self.assertEqual(r["full"]["total_net"], "1")
        self.assertEqual(r["difference"], {"status": "estimate", "partial_minus_full": "0"})

    def test_full_open_partial_closed(self):
        r = run(partial=[ex("a", "2", "110")])
        self.assertEqual((r["full"]["status"], r["partial"]["status"],
                          r["difference"]["status"]), ("unknown", "final", "unknown"))
        self.assertEqual(run(partial=[ex("a", "2", "110")], mark="100")
                         ["difference"], {"status": "estimate", "partial_minus_full": "20"})

    def test_mark_does_not_touch_closed(self):
        kw = dict(full=[ex("f", "2", "110")], partial=[ex("a", "1", "1"), ex("b", "1", "9")])
        self.assertEqual(run(**kw), run(mark="999999", **kw))

    def test_same_id_in_alternatives_and_both_record_forms(self):
        a = run(full=[ex("x", "2", "110", "1")], partial=[ex("x", "2", "110", "1")])
        b = run(full=[("x", "2", "110", "1")], partial=[["x", "2", "110", "1"]])
        self.assertEqual(a, b)
        self.assertEqual(a["difference"], {"status": "final", "partial_minus_full": "0"})

    def test_half_exit_like_a1(self):
        # Вход 100, стоп 90 (1R = 10), половина на 110, остаток на 120,
        # расход 0,1% оборота передан готовыми суммами: 0.1 + 0.055 + 0.06.
        r = run(qty="1", entry_fee="0.1", full=[ex("f", "1", "120", "0.12")],
                partial=[ex("a", "0.5", "110", "0.055"), ex("b", "0.5", "120", "0.06")])
        self.assertEqual(r["partial"]["total_net"], "14.785")  # 1.4785R
        self.assertEqual(r["full"]["total_net"], "19.78")      # 1.978R
        self.assertEqual(r["difference"]["partial_minus_full"], "-4.995")


class Exactness(unittest.TestCase):
    def test_tiny_beside_huge(self):
        r = run(qty="1", entry="1", entry_fee="0." + "0" * 59 + "1",
                full=[ex("f", "1", "1" + "0" * 60)], partial=[ex("a", "1", "1")])
        self.assertEqual(r["full"]["total_net"], "9" * 59 + "8." + "9" * 60)
        self.assertEqual(r["partial"]["total_net"], "-0." + "0" * 59 + "1")

    def test_beyond_int_string_limit(self):
        n = 5000
        r = run(qty="1", entry="1", entry_fee="0", full=[ex("f", "1", "1" + "0" * n)])
        self.assertEqual(r["full"]["total_net"], "9" * n)

    def test_hostile_outer_context(self):
        kw = dict(qty="0.3", entry="0.1234567", full=[ex("f", "0.3", "7654321.1", "0.01")],
                  partial=[ex("a", "0.1", "3.3333333")], mark="2.2222222")
        want = run(**kw)
        old = decimal.getcontext().copy()
        try:
            hostile = decimal.Context(prec=1, Emax=0, Emin=0, rounding=decimal.ROUND_UP,
                                      capitals=0, clamp=1, traps=list(old.flags))
            decimal.setcontext(hostile)
            before = repr(decimal.getcontext())
            self.assertEqual(run(**kw), want)
            self.assertEqual(repr(decimal.getcontext()), before)
        finally:
            decimal.setcontext(old)

    def test_canonical_text(self):
        r = run(qty="1.000", entry="00100.0", entry_fee="0.00",
                full=[ex("f", "1", "100.00", "0.0")], partial=[ex("a", "1.0", "200")])
        self.assertEqual(r["full"]["total_net"], "0")
        self.assertEqual(r["partial"]["total_net"], "100")

    def test_random_against_cash_flow_oracle(self):
        rng = random.Random(20261229)

        def num(low, scale):
            s = rng.randint(0, scale)
            v = rng.randint(low, 10 ** rng.randint(1, 9))
            return f"{v // 10**s}.{v % 10**s:0{s}d}" if s else str(v)

        def oracle(sign, qty, entry, fee, fills, mark):
            # Другая формула: денежный поток плюс стоимость остатка.
            left, cash = Fraction(qty), -sign * Fraction(qty) * Fraction(entry) - Fraction(fee)
            for f in fills:
                left -= Fraction(f["qty"])
                cash += sign * Fraction(f["qty"]) * Fraction(f["price"]) - Fraction(f["fee"])
            if left and mark is None:
                return left, None
            return left, cash + (sign * left * Fraction(mark) if left else 0)

        statuses = {"final": 0, "estimate": 0, "unknown": 0}
        for _ in range(5000):
            side = rng.choice(("long", "short"))
            units = rng.randint(1, 10 ** 6)
            show = lambda u: f"{u // 1000}.{u % 1000:03d}"
            pieces, left = [], units
            for i in range(rng.randint(0, 5)):
                if not left:
                    break
                u = left if rng.random() < .3 else rng.randint(1, left)
                left -= u
                pieces.append(ex(f"p{i}", show(u), num(1, 7), num(0, 7)))
            full = [ex("f", show(units), num(1, 7), num(0, 7))] if rng.random() < .7 else []
            mark = num(1, 7) if rng.random() < .6 else None
            entry, fee = num(1, 7), num(0, 7)
            r = compare(side, show(units), entry, fee, full, pieces, mark)
            sign, totals = (1 if side == "long" else -1), []
            for name, fills in (("full", full), ("partial", pieces)):
                left_q, total = oracle(sign, show(units), entry, fee, fills, mark)
                got = r[name]
                self.assertEqual(Fraction(got["remaining_qty"]), left_q)
                self.assertEqual(got["total_net"] is None, total is None)
                self.assertEqual(Fraction(got["fees_paid"]),
                                 Fraction(fee) + sum(Fraction(f["fee"]) for f in fills))
                self.assertEqual(Fraction(got["realized_gross"]), sign * sum(
                    Fraction(f["qty"]) * (Fraction(f["price"]) - Fraction(entry)) for f in fills))
                if total is not None:
                    self.assertEqual(Fraction(got["total_net"]), total)
                totals.append(total)
            d = r["difference"]
            statuses[d["status"]] += 1
            if None in totals:
                self.assertEqual(d, {"status": "unknown", "partial_minus_full": None})
            else:
                self.assertEqual(Fraction(d["partial_minus_full"]), totals[1] - totals[0])
                closed = r["full"]["remaining_qty"] == r["partial"]["remaining_qty"] == "0"
                self.assertEqual(d["status"], "final" if closed else "estimate")
        self.assertTrue(all(n > 100 for n in statuses.values()), statuses)


class Purity(unittest.TestCase):
    def test_inputs_unchanged_and_output_is_json(self):
        full, part = [ex("f", "2", "110")], [ex("a", "1", "110"), ["b", "0.5", "1", "0"]]
        saved = copy.deepcopy((full, part))
        r = compare("long", "2", "100", "1", full, part, "99")
        self.assertEqual((full, part), saved)
        self.assertEqual(json.loads(json.dumps(r)), r)
        r["full"]["total_net"] = "x"
        self.assertNotEqual(compare("long", "2", "100", "1", full, part, "99"), r)


class Rejection(unittest.TestCase):
    def bad(self, code, path, **kw):
        with self.assertRaises(CompareInputError) as caught:
            run(**kw)
        self.assertEqual((caught.exception.code, caught.exception.path), (code, path))

    def test_every_number_field(self):
        garbage = [(None, "MISSING"), (1, "TYPE"), (1.0, "TYPE"), (True, "TYPE"),
                   (float("nan"), "TYPE"), (decimal.Decimal("1"), "TYPE"), (b"1", "TYPE")]
        garbage += [(s, "FORMAT") for s in (
            "", " ", "NaN", "sNaN", "Infinity", "-inf", "1e3", "1E-3", "-1", "-0", "+1",
            " 1", "1 ", "1\n", "1_000", "1,5", ".5", "1.", "1.2.3", "0x1", "١", "１")]
        for value, code in garbage:
            for field in ("qty", "entry", "entry_fee", "mark"):
                if field == "mark" and value is None:
                    continue
                with self.subTest(field=field, value=value):
                    self.bad(code, field, **{field: value})
            for field in ("qty", "price", "fee"):
                for branch in ("full", "partial"):
                    record = ex("x", "2", "110")
                    record[field] = value
                    with self.subTest(branch=branch, field=field, value=value):
                        self.bad(code, f"{branch}[0].{field}", **{branch: [record]})

    def test_zero(self):
        for field in ("qty", "entry", "mark"):
            self.bad("RANGE", field, **{field: "0.00"})
        self.bad("RANGE", "partial[0].qty", partial=[ex("a", "0", "1")])
        self.bad("RANGE", "partial[0].price", partial=[ex("a", "1", "0")])
        run(entry_fee="0", partial=[ex("a", "1", "1", "0")])  # нулевая комиссия допустима

    def test_volume(self):
        self.bad("OVERSELL", "partial[1].qty", partial=[ex("a", "1", "1"), ex("b", "1.0000000001", "1")])
        self.bad("OVERSELL", "partial[1].qty", partial=[ex("a", "2", "1"), ex("b", "0.1", "1")])
        self.bad("OVERSELL", "full[0].qty", full=[ex("f", "3", "1")])
        self.bad("FULL_QTY", "full[0].qty", full=[ex("f", "1.9999999999", "1")])
        self.bad("FULL_COUNT", "full", full=[ex("f", "1", "1"), ex("g", "1", "1")])

    def test_ids(self):
        self.bad("ID_DUPLICATE", "partial[1].id", partial=[ex("a", "1", "1"), ex("a", "1", "1")])
        for ident, code in (("", "ID_EMPTY"), (" ", "ID_EMPTY"), (None, "MISSING"),
                            (1, "TYPE"), (True, "TYPE")):
            self.bad(code, "partial[0].id", partial=[ex(ident, "1", "1")])

    def test_record_shape(self):
        for field in ("id", "qty", "price", "fee"):
            record = ex("a", "1", "1")
            del record[field]
            self.bad("MISSING", "partial[0]", partial=[record])
        self.bad("FIELDS", "partial[0]", partial=[dict(ex("a", "1", "1"), slippage="1")])
        self.bad("MISSING", "partial[0]", partial=[("a", "1", "1")])
        self.bad("FIELDS", "partial[0]", partial=[("a", "1", "1", "0", "0")])
        for raw in (None, "abcd", 5):
            self.bad("TYPE", "partial[0]", partial=[raw])

    def test_containers_and_side(self):
        for raw in (None, "", {}, iter(())):
            for name in ("full", "partial"):
                args = {"full": [], "partial": [], name: raw}
                with self.assertRaises(CompareInputError) as caught:
                    compare("long", "1", "1", "0", args["full"], args["partial"])
                self.assertEqual((caught.exception.code, caught.exception.path), ("TYPE", name))
        for side in ("LONG", "buy", "", None, 1, True, ["long"]):
            self.bad("SIDE", "side", side=side)

    def test_bad_branch_rejects_whole_comparison(self):
        self.bad("OVERSELL", "partial[0].qty", full=[ex("f", "2", "110")], partial=[ex("a", "9", "1")])


if __name__ == "__main__":
    unittest.main()
```

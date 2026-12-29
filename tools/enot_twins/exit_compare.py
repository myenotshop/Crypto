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

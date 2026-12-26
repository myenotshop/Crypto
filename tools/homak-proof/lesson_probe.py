"""Два вида опор на синтетических данных. Никаких торговых команд."""
from dataclasses import asdict, dataclass
from fractions import Fraction
import json


@dataclass(frozen=True)
class Frame:
    name: str
    low: int
    high: int
    known: int


@dataclass(frozen=True)
class Bar:
    end: int
    high: int
    low: int
    close: int


@dataclass(frozen=True)
class Confirmation:
    # Внешняя метка для коррекции на выбранном локальном ТФ.
    frame: str
    pivot: int
    formed: int
    available: int


def evaluate(t, box, trend, bars, confirmations):
    """Только первая нисходящая коррекция и один внешний CONF. Цены в тиках."""
    def unknown(reason):
        return {"at": t, "status": "недостаточно данных", "reason": reason}

    if box is None or trend is None or box.known > t or trend.known > t:
        return unknown("нужны обе исходные рамки, уже известные на срезе")
    if box.name == trend.name or box.low >= box.high or trend.low >= trend.high:
        return unknown("нужны разные роли и корректные границы")
    if bars is None or confirmations is None:
        return unknown("нет свечей или недоступен источник CONF")
    # В этой фикстуре свечи доступны при закрытии. Полнота потока известна с t=1.
    history = sorted((b for b in bars if b.end <= t), key=lambda b: b.end)
    if t < 3 or [b.end for b in history] != list(range(1, t + 1)):
        return unknown("нужен непрерывный ряд с правой закрытой свечой")
    if any(None in (b.high, b.low, b.close) or not b.low <= b.close <= b.high
           for b in history):
        return unknown("неполная или противоречивая свеча")

    # Первая тройка — заранее заданное окно кандидата, без поиска движения.
    left, peak, right = history[:3]
    if not (left.high < peak.high > right.high and trend.low < peak.high < trend.high):
        return unknown("нет ожидаемого локального максимума")
    visible = [x for x in confirmations if x.available <= t and x.frame == trend.name]
    if len(visible) > 1:
        return unknown("поддерживается только один CONF")
    event = visible[0] if visible else None
    if event is not None:
        if not (event.pivot == peak.end and right.end < event.formed <= event.available):
            return unknown("некорректная привязка или время CONF")
        if history[event.formed - 1].close >= trend.low:
            return unknown("метка продолжения вниз расходится с ценой")
    sweep = next((b.end for b in history[3:] if b.low < trend.low < b.close), None)
    middle = Fraction(box.low + box.high, 2)
    return {
        "at": t, "status": "учебный разбор",
        "box": asdict(box), "midpoint": str(middle),
        "trend_id": trend.name, "initial_high": trend.high,
        "candidate": peak.high, "peak_at": peak.end, "swing_known_at": right.end,
        "pierce_and_return_at": sweep,
        "conf_formed_at": event.formed if event else None,
        "changed_at": event.available if event else None,
        "trend_high": peak.high if event else trend.high,
        # Только на текущей свече. Не оцениваем весь путь и не предсказываем исход.
        "touch_now": history[-1].low <= middle <= history[-1].high,
    }


BOX = Frame("H1-box", 100, 110, 0)
TREND = Frame("M5-trend", 100, 110, 0)
BARS = (
    Bar(1, 104, 101, 103), Bar(2, 106, 102, 104), Bar(3, 105, 101, 102),
    Bar(4, 103, 99, 101), Bar(5, 102, 98, 99), Bar(6, 100, 97, 98),
    Bar(7, 100, 97, 99), Bar(8, 104, 99, 103),
)
CONF = (Confirmation(TREND.name, 2, 6, 7),)


if __name__ == "__main__":
    for moment in (2, 3, 4, 6, 7, 8):
        print(json.dumps(evaluate(moment, BOX, TREND, BARS, CONF), ensure_ascii=False))

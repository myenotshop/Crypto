"""Проверка тождества до seen.coin(). Источники и даты задаёт вызывающая сторона.
Имена и контракты сравниваются буквально. Любое сокращение требует собственной записи.
По одной проверке имён допуск к материалу невозможен.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import re


def _stamp(value):
    """Прежняя запись времени seen.py в UTC, также допускаются секунды, Z и +00:00."""
    if not isinstance(value, str) or not re.fullmatch(
        r'[0-9]{4}-[0-9]{2}-[0-9]{2}(?:T[0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|\+00:00)?)?', value
    ):
        raise ValueError("Нужно время UTC")
    return datetime.fromisoformat(value.rstrip("Z")).replace(tzinfo=timezone.utc)


def _name(s):
    return isinstance(s, str) and s not in ("", "*", "?") and s.strip() == s and s.isprintable()


@dataclass(frozen=True)
class Window:
    symbol: str
    start: str
    end: str
    venue: str | None = None
    market: str | None = None
    contract: str | None = None

    def scope(self):
        return self.venue, self.market, self.contract

    def bounds(self):
        start, end = _stamp(self.start), _stamp(self.end)
        if start >= end:
            raise ValueError("Границы окна должны задавать непустой интервал")
        return start, end


@dataclass(frozen=True)
class Entry:
    window: Window
    instrument: str   # устойчивый номер выпуска внутри площадки, рынка и контракта
    family: str       # единая группа связанных инструментов во всём справочнике
    source: str
    available: str
    accepted: bool = False


@dataclass(frozen=True)
class Match:
    status: str
    reason: str
    sources: tuple[str, ...] = ()
    instrument: tuple[str, ...] | None = None
    family: str | None = None


@dataclass(frozen=True)
class Comparison:
    revision: str
    asof: str
    relation: str
    left: Match
    right: Match
    legacy: tuple[tuple[str, bool | None], ...]

    @property
    def clean(self):
        return False

    @property
    def review(self):
        # Сохраняем и прежнее предупреждение, даже если справочник различает инструменты.
        return self.relation != "different" or any(v is not False for _, v in self.legacy)


class Resolver:
    """Действует одна явно переданная версия. Скрытого текущего времени и загрузки справочника нет."""
    def __init__(self, revision, entries):
        if not _name(revision):
            raise ValueError("Нет версии справочника")
        self.revision = revision
        self._by_scope = {}
        for item in entries:
            w = item.window
            if not all(map(_name, (w.symbol, *w.scope(), item.instrument, item.family, item.source))):
                raise ValueError("Неполное основание идентичности")
            if type(item.accepted) is not bool:
                raise ValueError("Неверная отметка приёмки")
            start, end = w.bounds()
            self._by_scope.setdefault(w.scope(), []).append((_stamp(item.available), start, end, item))

    def resolve(self, window, *, asof):
        if not all(map(_name, (window.symbol, *window.scope()))):
            return Match("open", "missing_context")
        try:
            a, b = window.bounds()
            cutoff = _stamp(asof)
        except ValueError:
            return Match("open", "invalid_time")
        if b > cutoff:
            return Match("open", "future_window")
        visible = [(start, end, item) for known, start, end, item in self._by_scope.get(window.scope(), ())
                   if known <= cutoff and start < b and end > a]
        candidates = [(start, end, item) for start, end, item in visible if item.window.symbol == window.symbol]
        if not candidates:
            return Match("open", "no_evidence")
        sources = tuple(sorted({e.source for _, _, e in candidates}))
        if any(not e.accepted for _, _, e in candidates):
            return Match("open", "unconfirmed", sources)
        cursor = a
        for start, end, _ in sorted(candidates, key=lambda x: x[:2]):
            if start > cursor:
                return Match("open", "gap", sources)
            cursor = max(cursor, end)
        if cursor < b:
            return Match("open", "gap", sources)
        # Другой символ на том же контракте в те же даты не должен называть другой выпуск.
        identities = {(e.instrument, e.family) for _, _, e in visible}
        if len(identities) != 1:
            return Match("open", "conflict_or_change", tuple(sorted({e.source for _, _, e in visible})))
        instrument, family = next(iter(identities))
        return Match("resolved", "covered", sources, (*window.scope(), instrument), family)

    def compare(self, left, right, *, asof, versions=()):
        a, b = self.resolve(left, asof=asof), self.resolve(right, asof=asof)
        if "open" in (a.status, b.status):
            relation = "open"
        elif a.instrument == b.instrument:
            relation = "same_instrument" if a.family == b.family else "open"
        elif a.family == b.family:
            relation = "same_family"
        else:
            relation = "different"
        prior = tuple((name, _legacy(module, left.symbol, right.symbol)) for name, module in versions)
        return Comparison(self.revision, asof, relation, a, b, prior)


def _legacy(module, left, right):
    """Сравниваем только правила прежних имён. Реестр и сами окна не читаем."""
    if not (_name(left) and _name(right)):
        return None
    try:
        x, y = module.coin(left), module.coin(right)
        return bool(module.same(x, y)) if hasattr(module, "same") else x == y
    except ValueError:
        return None


def annotate(previous, comparison):
    """Дополнение копии ответа seen.ask. Прежний запрет, оценка и список виденного сохранены."""
    if not isinstance(previous, dict) or previous.get("clean") is not False:
        raise ValueError("Неизвестный формат ответа seen.ask")
    return dict(previous, clean=False, identity=comparison, identity_review=comparison.review)

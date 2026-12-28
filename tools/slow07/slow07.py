"""SLOW07. Замороженное утверждение, скрытые ошибки и право промолчать. Только синтетика.

Правило и обоснование в PLAN.md. Доли в тысячных, время целое.
"""
import hashlib
import json
from bisect import bisect_left
from functools import lru_cache
from types import MappingProxyType

N, FEW, LAST, GAPS = 80, 4, 12, 3
SHIFTS = (150, 300)
HIT, MISS = 1, 0


def factors(p0):
    """Для каждой величины ослабления: множитель за ошибку, множитель за успех."""
    return [((1000 - q) / (1000 - p0), q / p0) for q in (p0 - s for s in SHIFTS)]


def scores(p0, outcomes, size=N):
    """M(1), M(2), ... по порядку позиций. Начало ослабления неизвестно, вес каждого 1/size."""
    (e1, h1), (e2, h2) = factors(p0)
    a = b = 0.0
    for n, y in enumerate(outcomes, 1):
        a, b = (a + 1 / size) * (h1 if y else e1), (b + 1 / size) * (h2 if y else e2)
        yield (a + b) / 2 + 1 - n / size


@lru_cache(maxsize=4096)
def path(p0, outcomes):
    """Чистая функция; кэш только избавляет от повторного счёта одинаковых рядов."""
    return tuple(scores(p0, outcomes))


def passport(series, guess, p0, times):
    """Всё, что Енот обещает заранее. times — пары (решение, срок) для каждой позиции."""
    if (not isinstance(series, str) or not series or type(p0) is not int
            or not max(SHIFTS) < p0 < 1000 or type(guess) is not int or guess not in (0, 1)):
        raise ValueError('bad claim')
    times = tuple((at, due) for at, due in times)
    if len(times) != N or any(type(x) is not int for t in times for x in t):
        raise ValueError(f'exactly {N} integer positions')
    if any(due <= at for at, due in times) or \
       any(a[0] >= b[0] or a[1] > b[1] for a, b in zip(times, times[1:])):
        raise ValueError('positions must be ordered and due later')
    body = json.dumps([series, guess, p0, times], separators=(',', ':'))
    return dict(series=series, guess=guess, p0=p0, times=times,
                sha=hashlib.sha256(body.encode()).hexdigest())


def judge(p0, seen, H, Hw, pessimism=True, silence=True, fill=True):
    """Карточка по наступившим позициям. seen: HIT, MISS или None, если исход неизвестен."""
    best = tuple(HIT if y is None else y for y in seen if fill or y is not None)
    place = range(len(seen)) if fill else [i for i, y in enumerate(seen) if y is not None]
    lows = path(p0, best) or (1.0,)
    highs = path(p0, tuple(MISS if y is None else y for y in seen)) or (1.0,)
    low, high, shadow = lows[-1], highs[-1], max(highs) >= H
    trigger = next(i for i, x in zip(place, lows) if x >= H) if max(lows) >= H else None
    known = sum(y is not None for y in seen)
    gaps = sum(y is None for y in seen[-LAST:])
    why = ('weakened' if trigger is not None else
           'confident' if not silence else
           'scarce' if known < FEW or gaps > GAPS else
           'suspect' if low >= Hw else
           'undetermined' if pessimism and (shadow or high >= Hw) else 'confident')
    return dict(why=why, trigger=trigger, due=len(seen), known=known, gaps=gaps,
                low=round(low, 6), high=round(high, 6))


class Watch:
    """Один ряд, один паспорт. Карточки только добавляются, перезапуска нет."""

    def __init__(self, claim, H, Hw, **variant):
        # Rebuild/verify the passport, rather than trusting a caller-owned dict.
        # The immutable view holds no nested mutable values.
        if not isinstance(claim, dict) or set(claim) != {'series', 'guess', 'p0', 'times', 'sha'}:
            raise ValueError('invalid claim fields')
        checked = passport(claim['series'], claim['guess'], claim['p0'], claim['times'])
        if checked['sha'] != claim['sha']:
            raise ValueError('passport SHA mismatch')
        self._claim = MappingProxyType(checked)
        self._args = MappingProxyType(dict(H=H, Hw=Hw, **variant))
        self._known, self._cards, self._clock = {}, [], None
        self._dues = tuple(due for _, due in checked['times'])

    @property
    def claim(self):
        return self._claim

    @property
    def args(self):
        return self._args

    @property
    def dues(self):
        return self._dues

    @property
    def known(self):
        return MappingProxyType(self._known)

    @property
    def cards(self):
        return tuple(dict(c) for c in self._cards)

    @property
    def clock(self):
        return self._clock

    def _tick(self, t):
        if type(t) is not int or self.clock is not None and t < self.clock:
            raise ValueError('cannot backdate')
        self._clock = t

    def observe(self, i, received, y):
        if type(i) is not int or not 0 <= i < N or type(y) is not int or y not in (0, 1):
            raise ValueError('unknown position or outcome')
        if i in self.known:
            if self.known[i] != (received, y):
                raise ValueError('conflicting outcome')
            return
        if received < self.claim['times'][i][1]:
            raise ValueError('outcome before its due time')
        self._tick(received)
        self._known[i] = (received, y)

    def decide(self):
        """Следующая по паспорту позиция. Исход, пришедший в тот же миг, ещё не виден."""
        i = len(self._cards)
        if i == N:
            raise ValueError('series is over')
        at = self.claim['times'][i][0]
        self._tick(at)
        good, late, known = self.claim['guess'], (at,), self.known
        rows = [known.get(j, late) for j in range(bisect_left(self.dues, at))]     # срок строго раньше at
        seen = [None if r[0] >= at else int(r[1] == good) for r in rows]
        card = dict(judge(self.claim['p0'], seen, **self.args), i=i, at=at, claim=self.claim['sha'])
        sure = card['why'] == 'confident'
        card.update(answer=self.claim['guess'] if sure else None, p=self.claim['p0'] if sure else None)
        self._cards.append(card)
        return dict(card)

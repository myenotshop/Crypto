"""AUDIT07. Случайная повторная сверка пропавших исходов. Только синтетика, правило в PLAN.md.

Требует slow07.py из 76fb9d37 на пути импорта.
"""
import hashlib
import json
import math
from types import MappingProxyType
from functools import lru_cache

from slow07 import HIT, N, SHIFTS, judge, path, passport

GRACE, FULL, LIMIT = 30, 20, 20.0       # отсрочка, B при котором π = 1, порог 1/0.05


@lru_cache(maxsize=65536)
def draw(secret, i):
    """Жребий позиции: 0 <= U < 1, воспроизводится по секрету."""
    return int.from_bytes(hashlib.sha256(f'{secret}/{i}'.encode()).digest()[:6], 'big') / 2 ** 48


@lru_cache(maxsize=4096)
def weighted(p0, zs, size=N):
    """Счёт SLOW07, где вместо «ошибка/успех» стоит оценка ошибки Z >= 0."""
    m = 1 - p0 / 1000
    l1, l2 = (s / 1000 / (p0 / 1000 * m) for s in SHIFTS)
    a = b = 0.0
    out = []
    for n, z in enumerate(zs, 1):
        a, b = (a + 1 / size) * (1 + l1 * (z - m)), (b + 1 / size) * (1 + l2 * (z - m))
        out.append((a + b) / 2 + 1 - n / size)
    return tuple(out)


class Audit:
    """Один ряд, один паспорт, один жребий. method: 'fill' — подстановка, 'audit' — (F + W)/2."""

    # The public interface is read-only. This is not a security boundary against
    # hostile Python code in the same process, nor does it protect a leaked seed.
    def __init__(self, claim, budget, secret, limits, method='audit'):
        if type(budget) is not int or not 0 <= budget <= FULL or method not in ('fill', 'audit'):
            raise ValueError('bad audit passport')
        if type(secret) is not str or not secret or type(claim['series']) is not str or type(claim['guess']) is not int:
            raise ValueError('bad audit passport')
        frozen = passport(claim['series'], claim['guess'], claim['p0'], claim['times'])
        if frozen['sha'] != claim['sha']:
            raise ValueError('claim digest mismatch')
        H, Hw = limits['H'], limits['Hw']
        if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in (H, Hw)) or H < Hw:
            raise ValueError('bad thresholds')
        self._claim = MappingProxyType(frozen)
        self._B, self._pi, self._secret = budget, budget / FULL, secret
        self._H, self._Hw, self._method = H, Hw, method
        body = [frozen['sha'], budget, GRACE, LIMIT, method, H, Hw,
                hashlib.sha256(secret.encode()).hexdigest()]
        self._sha = hashlib.sha256(json.dumps(body).encode()).hexdigest()
        self._known, self._asked, self._fate = {}, {}, {}
        self._answered = {}
        self._next = self._step = 0
        self._clock = None
        self._requests, self._cards = {}, {}

    @property
    def claim(self): return self._claim
    @property
    def B(self): return self._B
    @property
    def pi(self): return self._pi
    @property
    def secret(self): return self._secret
    @property
    def H(self): return self._H
    @property
    def Hw(self): return self._Hw
    @property
    def method(self): return self._method
    @property
    def sha(self): return self._sha
    @property
    def known(self): return MappingProxyType(self._known)
    @property
    def asked(self): return MappingProxyType(self._asked)
    @property
    def fate(self): return MappingProxyType(self._fate)
    @property
    def answered(self): return MappingProxyType(self._answered)
    @property
    def next(self): return self._next
    @property
    def step(self): return self._step
    @property
    def clock(self): return self._clock

    def _tick(self, t):
        if type(t) is not int or self.clock is not None and t < self.clock:
            raise ValueError('cannot backdate')
        self._clock = t

    def observe(self, i, received, y, audit=False):
        """Исход из первого канала или ответ на запрос. Повтор безвреден, противоречие — отказ."""
        if type(i) is not int or not 0 <= i < N or type(y) is not int or y not in (0, 1):
            raise ValueError('unknown position or outcome')
        if type(received) is not int or type(audit) is not bool:
            raise ValueError('bad receipt time or channel')
        if received < self.claim['times'][i][1]:
            raise ValueError('outcome before its due time')
        if audit and (i not in self.asked or received <= self.asked[i]):
            raise ValueError('answer without a request')
        if i in self.known and self.known[i][1] != y:
            raise ValueError('conflicting outcome')
        self._tick(received)
        self._known.setdefault(i, (received, y))
        if audit:
            self._answered.setdefault(i, (received, y))

    def _visible(self, i, at):
        return i in self.known and self.known[i][0] < at

    def _select_requests(self, at):
        """Кандидаты к моменту at по порядку позиций. Каждый рассматривается один раз."""
        out = []
        while self.next < N and self.claim['times'][self.next][1] + GRACE <= at:
            i, self._next = self.next, self.next + 1
            if self._visible(i, at):
                continue
            if len(self.asked) >= self.B:
                self._fate[i] = 1                            # π = 0: жребия не было
            elif draw(self.secret, i) < self.pi:
                self._fate[i], self._asked[i] = 1 / self.pi, at
                out.append(i)
            else:
                self._fate[i] = 0
        return out

    def advance(self):
        """Момент следующего решения: сначала жребий, потом карточка."""
        if self.step == N:
            raise ValueError('series is over')
        at = self.claim['times'][self.step][0]
        self._tick(at)
        self._step += 1
        batch = tuple(self._select_requests(at))
        self._requests[at] = batch
        self._cards[at] = self._compute_card(at)
        return at, list(batch)

    def requests(self, at):
        """Повторное чтение уже зарегистрированного пакета, не новая отправка."""
        if type(at) is not int or at not in self._requests:
            raise ValueError('no registered decision')
        return list(self._requests[at])

    def card(self, at):
        """Исторический снимок, который не пересчитывается поздними исходами."""
        if type(at) is not int or at not in self._cards:
            raise ValueError('no registered decision')
        return dict(self._cards[at])

    def _compute_card(self, at):
        p0, good = self.claim['p0'], self.claim['guess']
        due = [i for i, t in enumerate(self.claim['times']) if t[1] < at]
        seen = [int(self.known[i][1] == good) if self._visible(i, at) else None for i in due]
        c = judge(p0, seen, self.H, self.Hw)
        if self.method == 'audit':
            best = path(p0, tuple(HIT if y is None else y for y in seen))
            heavy = weighted(p0, tuple(0 if y is None or y else self.fate.get(i, 1) for i, y in zip(due, seen)))
            both = [(f + w) / 2 for f, w in zip(best, heavy)]
            hit = next((i for i, x in enumerate(both) if x >= LIMIT), None)
            why = 'weakened' if hit is not None else 'suspect' if c['why'] == 'weakened' else c['why']
            c.update(why=why, trigger=hit, score=round(both[-1], 6) if both else 1.0)
        sure = c['why'] == 'confident'
        return dict(c, i=self.step - 1, at=at, claim=self.sha, asked=len(self.asked),
                    answer=good if sure else None, p=p0 if sure else None)

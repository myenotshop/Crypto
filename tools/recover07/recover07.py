"""RECOVER07. Возврат уверенности после сигнала AUDIT07. Только синтетика, правило в PLAN.md."""
import hashlib
import json
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from math import comb

SIZE, WINDOWS, TAIL = 50, 2, 10            # позиций в окне, окон, решений на поздние ответы
DROP, ALPHA = 150, Fraction(1, 20)         # q = p0 - 0.15, бюджет на один сигнал
GRACE, ASKS = 30, 10                       # отсрочка запроса, запросов на окно
TICKS = SIZE * WINDOWS + TAIL


@lru_cache(maxsize=None)
def need(p0):
    """Наименьшее k, при котором P(Bin(SIZE, q) >= k) <= ALPHA / WINDOWS. Точная арифметика."""
    q, tail = Fraction(p0 - DROP, 1000), Fraction(0)
    for k in range(SIZE, -1, -1):
        tail += comb(SIZE, k) * q ** k * (1 - q) ** (SIZE - k)
        if tail > ALPHA / WINDOWS:
            return k + 1


@dataclass(frozen=True)
class Card:
    gate: str
    step: int
    at: int
    state: str                  # waiting, opened, refused
    window: int | None          # какое окно дало возврат
    good: tuple                 # подтверждённые успехи по окнам
    known: tuple                # подтверждённые исходы по окнам
    asked: int


class Gate:
    """Один сигнал, один паспорт, карточки только добавляются. times — (решение, срок), TICKS пар."""

    def __init__(self, signal, p0, guess, times):
        s = json.loads(json.dumps(signal))                      # копия: исходный словарь больше не важен
        if s.get('why') != 'weakened' or type(s.get('at')) is not int or not isinstance(s.get('claim'), str):
            raise ValueError('no weakening signal')
        if type(p0) is not int or not DROP < p0 < 1000 or type(guess) is not int or guess not in (0, 1):
            raise ValueError('bad claim')
        times = tuple((at, due) for at, due in times)
        if len(times) != TICKS or any(type(x) is not int for t in times for x in t):
            raise ValueError(f'exactly {TICKS} integer positions')
        if times[0][0] <= s['at'] or any(due <= at for at, due in times) or \
           any(a[0] >= b[0] or a[1] > b[1] for a, b in zip(times, times[1:])):
            raise ValueError('positions must follow the signal in order')
        self._body = json.dumps([s, p0, guess, times, SIZE, WINDOWS, TAIL, DROP, str(ALPHA), GRACE, ASKS],
                                sort_keys=True, separators=(',', ':'))
        self._sha = hashlib.sha256(self._body.encode()).hexdigest()
        self._start, self._guess, self._need, self._times = s['at'], guess, need(p0), times
        self._place = {at: i for i, (at, _) in enumerate(times[:SIZE * WINDOWS])}
        self._known, self._asked, self._cards = {}, {}, []
        self._next = 0                                          # следующий кандидат на запрос
        self._clock = s['at']

    sha = property(lambda self: self._sha)
    passport = property(lambda self: self._body)
    cards = property(lambda self: tuple(self._cards))
    state = property(lambda self: self._cards[-1].state if self._cards else 'waiting')

    def _tick(self, t):
        if type(t) is not int or t < self._clock:
            raise ValueError('cannot backdate')
        self._clock = t

    def observe(self, position, received, y, audit=False):
        """position — тик решения. True, если это новое доказательство, False для старого или повторного исхода."""
        if type(position) is not int or type(received) is not int or type(y) is not int or y not in (0, 1) or type(audit) is not bool:
            raise ValueError('bad outcome')
        if position <= self._start:
            return False                                        # решено до сигнала: восстановленное старое не считается
        if position not in self._place:
            if any(position == at for at, _ in self._times):
                return False                                    # позиция после окон
            raise ValueError('unknown position')
        i = self._place[position]
        if received < self._times[i][1]:
            raise ValueError('outcome before its due time')
        if audit and (i not in self._asked or received <= self._asked[i]):
            raise ValueError('answer without a request')
        if i in self._known:
            if self._known[i][1] != y:
                raise ValueError('conflicting outcome')
            return False
        self._tick(received)
        self._known[i] = (received, y)
        return True

    def _count(self, at):
        good, known = [0] * WINDOWS, [0] * WINDOWS
        for i, (received, y) in self._known.items():
            if received < at:
                known[i // SIZE] += 1
                good[i // SIZE] += y == self._guess
        return tuple(good), tuple(known)

    def advance(self):
        """Следующее решение по паспорту: карточка и позиции, которые пора запросить. Другого входа нет."""
        step = len(self._cards)
        if step == TICKS:
            raise ValueError('gate is over')
        at = self._times[step][0]
        self._tick(at)
        good, known = self._count(at)
        state, window, asks = self.state, self._cards[-1].window if step else None, []
        dead = [k - g > SIZE - self._need for g, k in zip(good, known)]    # ошибок больше, чем допускает окно
        if state == 'waiting':
            window = next((w for w, g in enumerate(good) if g >= self._need), None)
            state = 'opened' if window is not None else 'refused' if all(dead) or step == TICKS - 1 else 'waiting'
        while self._next < SIZE * WINDOWS and self._times[self._next][1] + GRACE <= at:
            i, self._next = self._next, self._next + 1
            w = i // SIZE
            if state == 'waiting' and not dead[w] and not (i in self._known and self._known[i][0] < at) \
                    and sum(j // SIZE == w for j in self._asked) < ASKS:
                self._asked[i] = at
                asks.append(self._times[i][0])
        card = Card(self._sha, step, at, state, window, good, known, len(self._asked))
        self._cards.append(card)
        return card, tuple(asks)


class Journal:
    """Сигналы навыка не стираются. По одному ряду один gate, после отказа автоматической попытки нет."""

    def __init__(self):
        self._gates = []

    signals = property(lambda self: tuple(json.loads(g.passport)[0] for g in self._gates))

    def open(self, signal, p0, guess, times):
        new = Gate(signal, p0, guess, times)
        for old in self._gates:
            if old.sha == new.sha:
                return old                                      # перезапуск: то же накопленное, не чистый лист
            if json.loads(old.passport)[0]['claim'] == signal['claim']:
                raise ValueError('this series already has its gate')
        if self._gates:
            last = self._gates[-1]
            if last.state != 'opened':
                raise ValueError('previous weakness is not resolved')
            if signal['at'] <= next(c.at for c in last.cards if c.state == 'opened'):
                raise ValueError('signal belongs to the closed episode')
        self._gates.append(new)
        return new

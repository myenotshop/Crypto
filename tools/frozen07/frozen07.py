"""FROZEN07. Проверка ранее записанного утверждения. Только синтетика, без сети и сделок.

Утверждение «в этом контексте направление g сбывается не реже p0» записывается в карточку
решения до её исхода и больше не меняется. Текущая оценка живёт отдельно. План в PLAN.md.
"""
import json
import sqlite3
from bisect import bisect_right, insort
from math import sqrt

MODEL = 'frozen07/2'  # new claim support semantics; do not mix old journals
DAY = 86_400_000
DEFAULTS = dict(mode='first', z=0, H=50, Hw=3, alts=[500], mute=True)   # lab07f.py tune, seed 30000-30119
# Текущая оценка и отказы повторяют DRIFT07 ba588c88.
W, SHADOW_N, PUBLISH_N, GATE = 20, 4, 6, 750
LOOK, MAX_LOST, FRESH, FRESH_AGE = 8, 2, 3, 30 * DAY
STEP, TOP = 30, 950             # шаг усиления и потолок p0 в тысячных


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def estimate(ys):
    n, yes = len(ys), sum(ys)
    if n < SHADOW_N or 2 * yes == n:
        return None, None
    return int(2 * yes > n), 1000 * (max(yes, n - yes) + 2) // (n + 4)


def factor(p0, q, hit):
    """Множитель счёта; при настоящей вероятности не ниже p0 его среднее не выше 1."""
    return q / p0 if hit else (1000 - q) / (1000 - p0)


class Trial:
    """Счёт против одного утверждения. Само утверждение только читается."""

    def __init__(self, claim, place, params):
        self.claim, self.place, self.p = claim, place, params
        self.alts = [q for q in params['alts'] if q < claim['p0']]
        self.restart()

    def restart(self):
        self.last, self.used, self.hits = self.place - 1, 0, 0
        self.scores, self.crossed = [1.0] * len(self.alts), None

    def feed(self, i, y):
        self.last = i
        self.used += 1
        hit = y == self.claim['guess']
        self.hits += hit
        self.scores = [max(s, 1.0) * factor(self.claim['p0'], q, hit)
                       for s, q in zip(self.scores, self.alts)]
        if self.crossed is None and self.score >= self.p['H']:
            self.crossed = i
            self.proof = dict(score=round(self.score, 6), used=self.used, hits=self.hits)

    @property
    def score(self):
        return max(self.scores, default=1.0)


class Context:
    """Состояние контекста выводится из записанных карточек и допущенных исходов."""

    def __init__(self, params):
        self.p = params
        self.cards, self.known, self.arrived = [], {}, []
        self.order = []                            # известные места в порядке решений
        self.cut, self.broken, self.alarms = -1, None, 0
        self.trials = []

    def add(self, card, where):
        """Записанная карточка — единственный источник утверждений и тревог."""
        i = len(self.cards)
        self.cards.append(card)
        if card['alarm']:
            self.cut, self.broken = where[card['alarm']['trigger']][1], card['alarm']['trigger']
            self.alarms += 1
            self.trials = []
        if card['claim']:
            self.trials.append(Trial(card['claim'], i, self.p))

    def admit(self, at):
        ready = sorted((i, y) for r, i, y in self.arrived if r < at)
        if not ready:
            return
        self.arrived = [x for x in self.arrived if x[0] >= at]
        self.known.update(ready)
        for i, _ in ready:
            insort(self.order, i)
        for t in self.trials:
            mine = [(i, y) for i, y in ready if i >= t.place]
            if mine and mine[0][0] < t.last:       # поздний исход: пересчёт в порядке решений
                t.restart()
                mine = [(i, self.known[i]) for i in self.order if i >= t.place]
            for i, y in mine:
                t.feed(i, y)

    def judge(self, at):
        self.admit(at)
        trials, alarm, cut = self.trials, None, self.cut
        hit = min((t for t in trials if t.crossed is not None),
                  key=lambda t: (t.crossed, t.place), default=None)
        if hit:
            alarm = dict(claim=hit.claim['id'], original=hit is trials[0],
                         trigger=self.cards[hit.crossed]['id'], **hit.proof)
            cut, trials = hit.crossed, []
        memory = [self.known[i] for i in self.order[bisect_right(self.order, cut):]]
        ys = memory[-W:]
        guess, conf = estimate(ys)
        due = [i for i in range(max(0, len(self.cards) - 4 * LOOK), len(self.cards))
               if self.cards[i]['due'] < at][-LOOK:]
        missing = sum(i not in self.known for i in due)
        fresh = 0
        for i in range(len(self.cards) - 1, -1, -1):
            if self.cards[i]['at'] < at - FRESH_AGE or fresh == FRESH:
                break
            fresh += i in self.known
        score = max((t.score for t in trials), default=1.0)
        warning = score >= self.p['Hw']
        why = ('few' if len(ys) < PUBLISH_N else
               'tie' if guess is None else
               'blind' if missing > MAX_LOST else
               'stale' if fresh < FRESH else
               'warning' if warning and self.p['mute'] else
               'low_confidence' if conf < GATE else 'published')
        # Сколько наступивших исходов после первого утверждения так и не известно.
        unknown = sum(i not in self.known and self.cards[i]['due'] < at
                      for i in range(trials[0].place, len(self.cards))) if trials else 0
        return dict(answer=guess if why == 'published' else None, guess=guess, confidence=conf,
                    why=why, n=len(ys), yes=sum(ys), missing=missing, warning=warning,
                    score=round(score, 6), unknown=unknown, alarm=alarm,
                    segment=alarm['trigger'] if alarm else self.broken,
                    alarms=self.alarms + bool(alarm),
                    claim=self.claim(why, warning, guess, conf, memory, trials))

    def claim(self, why, warning, guess, conf, memory, trials):
        """Новая запись. Уже существующие не трогаются."""
        if why != 'published' or warning:
            return None
        if not trials:
            return dict(guess=guess, p0=min(conf, TOP), n=min(len(memory), W))
        if self.p['mode'] == 'first' or trials[0].claim['guess'] != guess:
            return None
        n = len(memory)
        p = (sum(y == guess for y in memory) + 1) / (n + 2)
        p0 = min(TOP, int(1000 * (p - self.p['z'] * sqrt(p * (1 - p) / n))))
        if p0 < max(t.claim['p0'] for t in trials) + STEP:
            return None
        return dict(guess=guess, p0=p0, n=n)


class Monitor:
    """Журнал только на добавление. Один файл — один опыт с неизменными порогами."""

    def __init__(self, path=':memory:', **params):
        if set(params) - set(DEFAULTS):
            raise ValueError('unknown parameter')
        self.p = {**DEFAULTS, **params}
        self.contexts, self.where, self.clock = {}, {}, None
        self.db = sqlite3.connect(path, isolation_level=None)
        try:
            self.db.execute('CREATE TABLE IF NOT EXISTS log('
                            'seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, body TEXT NOT NULL)')
            head = encode(dict(model=MODEL, **self.p))
            old = self.db.execute('SELECT kind,body FROM log ORDER BY seq').fetchall()
            if not old:
                self._log('model', head)
            elif old[0] != ('model', head):
                raise ValueError('different version or parameters')
            for kind, body in old[1:]:
                row = json.loads(body)
                self._place(row, body) if kind == 'card' else self._arrive(**row)
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def _log(self, kind, body):
        self.db.execute('INSERT INTO log(kind,body) VALUES (?,?)', (kind, body))

    def _place(self, card, body):
        ctx = self.contexts.setdefault(card['context'], Context(self.p))
        self.where[card['id']] = [ctx, len(ctx.cards), None, body]
        ctx.add(card, self.where)
        self.clock = card['at']

    def _arrive(self, id, received, y):
        slot = self.where[id]
        slot[2] = (received, y)
        slot[0].arrived.append((received, slot[1], y))
        self.clock = received

    def _tick(self, t):
        if type(t) is not int:
            raise ValueError('integer time required')
        if self.clock is not None and t < self.clock:
            raise ValueError('cannot backdate')

    def recall(self, id):
        """Копия записанной карточки: правка копии журнал не меняет."""
        return json.loads(self.where[id][3])

    def decide(self, id, context, at, due):
        if not all(isinstance(x, str) and x for x in (id, context)):
            raise ValueError('id and context required')
        if id in self.where:                       # повтор возвращает исходную карточку
            card = self.recall(id)
            if (card['context'], card['at'], card['due']) != (context, at, due):
                raise ValueError('conflicting decision')
            return card
        self._tick(at)
        if type(due) is not int or due <= at:
            raise ValueError('outcome must be due later')
        ctx = self.contexts.setdefault(context, Context(self.p))
        card = dict(id=id, context=context, at=at, due=due, **ctx.judge(at))
        if card['claim']:
            card['claim']['id'] = id
        body = encode(card)
        self._log('card', body)
        self._place(card, body)
        return self.recall(id)

    def observe(self, id, received, y):
        if id not in self.where:
            raise ValueError('unknown episode')
        if type(y) is not int or y not in (0, 1):
            raise ValueError('outcome must be 0 or 1')
        ctx, i, old, _ = self.where[id]
        if old:
            if old != (received, y):
                raise ValueError('conflicting outcome')
            return
        self._tick(received)
        if received < ctx.cards[i]['due']:
            raise ValueError('outcome before its horizon')
        self._log('outcome', encode(dict(id=id, received=received, y=y)))
        self._arrive(id, received, y)

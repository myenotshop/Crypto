"""DRIFT07. Енот спорит с собственной уверенностью. Только синтетика, без сети и сделок.

Поток: python3 drift07.py [--db файл] < поток.jsonl > карточки.jsonl
  {"op":"decide","id":"e1","context":"high","at":0,"due":900000}
  {"op":"outcome","id":"e1","received":900000,"y":1}
Время в мс, строки в порядке наступления. Правила и критерии в PLAN.md.
"""
import json
import sqlite3
import sys

MODEL = 'drift07/1'
DAY = 86_400_000
DEFAULTS = dict(H=50, W=20, warn=0)     # выбраны lab07.py tune на seed 1000-1039
SHADOW_N, PUBLISH_N, GATE = 4, 6, 750   # уверенность в тысячных
LOOK, MAX_LOST = 8, 2
FRESH, FRESH_AGE = 3, 30 * DAY


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def estimate(ys):
    """(направление или None, уверенность в тысячных) по исходам 0/1."""
    n, yes = len(ys), sum(ys)
    if n < SHADOW_N or 2 * yes == n:
        return None, None
    return int(2 * yes > n), 1000 * (max(yes, n - yes) + 2) // (n + 4)


class Context:
    """Состояние одного контекста, полностью выводимое из карточек и известных исходов."""

    def __init__(self, params):
        self.p = params
        self.cards = []          # [(порядковый номер, карточка)]
        self.known = {}          # место в cards -> исход
        self.arrived = []        # [(received, место, y)] ещё не допущенные к решению
        self.reset()

    def reset(self):
        self.done, self.memory, self.wealth = -1, [], 1.0
        self.broken, self.alarms = None, 0

    def step(self, i):
        card, y = self.cards[i], self.known[i]
        self.done = i
        self.memory.append(y)
        # Прогноз старого отрезка не судит новое правило.
        if card['guess'] is None or card['segment'] != self.broken:
            return
        c = card['confidence'] / 1000
        self.wealth = max(self.wealth, 1.0) * (0.5 / c if card['guess'] == y else 0.5 / (1 - c))
        if self.wealth >= self.p['H']:
            self.broken, self.memory, self.wealth = card['id'], [], 1.0
            self.alarms += 1

    def admit(self, at):
        """Допустить исходы, полученные строго до решения."""
        ready = sorted((i, y) for r, i, y in self.arrived if r < at)
        if not ready:
            return
        self.arrived = [x for x in self.arrived if x[0] >= at]
        self.known.update(ready)
        if ready[0][0] < self.done:      # поздний исход старого эпизода: пересчёт по порядку
            self.reset()
            todo = sorted(self.known)
        else:
            todo = [i for i, _ in ready]
        for i in todo:
            self.step(i)

    def judge(self, at):
        self.admit(at)
        ys = self.memory[-self.p['W']:]
        guess, conf = estimate(ys)
        due = [i for i in range(max(0, len(self.cards) - 4 * LOOK), len(self.cards))
               if self.cards[i]['due'] < at][-LOOK:]
        missing = sum(i not in self.known for i in due)
        fresh = 0
        for i in range(len(self.cards) - 1, -1, -1):
            if self.cards[i]['at'] < at - FRESH_AGE or fresh == FRESH:
                break
            fresh += i in self.known
        why = ('few' if len(ys) < PUBLISH_N else
               'tie' if guess is None else
               'blind' if missing > MAX_LOST else
               'stale' if fresh < FRESH else
               'suspicious' if self.p['warn'] and self.wealth >= self.p['warn'] else
               'low_confidence' if conf < GATE else 'published')
        return dict(answer=guess if why == 'published' else None, guess=guess, confidence=conf,
                    why=why, n=len(ys), yes=sum(ys), wealth=round(self.wealth, 6),
                    segment=self.broken, alarms=self.alarms, missing=missing)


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
                self._place(row) if kind == 'card' else self._arrive(**row)
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def _log(self, kind, body):
        self.db.execute('INSERT INTO log(kind,body) VALUES (?,?)', (kind, body))

    def _place(self, card):
        ctx = self.contexts.setdefault(card['context'], Context(self.p))
        ctx.cards.append(card)
        self.where[card['id']] = [ctx, len(ctx.cards) - 1, None]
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
        ctx, i, _ = self.where[id]
        return dict(ctx.cards[i])

    def decide(self, id, context, at, due):
        if not all(isinstance(x, str) and x for x in (id, context)):
            raise ValueError('id and context required')
        if id in self.where:             # повтор возвращает исходную карточку
            card = self.recall(id)
            if (card['context'], card['at'], card['due']) != (context, at, due):
                raise ValueError('conflicting decision')
            return card
        self._tick(at)
        if type(due) is not int or due <= at:
            raise ValueError('outcome must be due later')
        ctx = self.contexts.setdefault(context, Context(self.p))
        card = dict(id=id, context=context, at=at, due=due, **ctx.judge(at))
        self._log('card', encode(card))
        self._place(card)
        return dict(card)

    def observe(self, id, received, y):
        if id not in self.where:
            raise ValueError('unknown episode')
        if type(y) is not int or y not in (0, 1):
            raise ValueError('outcome must be 0 or 1')
        ctx, i, old = self.where[id]
        if old:
            if old != (received, y):
                raise ValueError('conflicting outcome')
            return
        self._tick(received)
        if received < ctx.cards[i]['due']:
            raise ValueError('outcome before its horizon')
        self._log('outcome', encode(dict(id=id, received=received, y=y)))
        self._arrive(id, received, y)


def explain(card):
    """Короткое объяснение карточки обычными словами."""
    side = {1: 'продолжение', 0: 'остановку', None: 'ничего определённого'}[card['guess']]
    if card['why'] == 'published':
        return (f"Ожидаю {side}, уверенность {card['confidence']/10:.0f} %. "
                f"Продолжение было в {card['yes']} из {card['n']} последних эпизодов.")
    reason = dict(few='после начала или последней поломки мало проверенных эпизодов',
                  tie='примеры разделились поровну',
                  blind=f"не пришли исходы {card['missing']} из последних {LOOK} эпизодов",
                  stale='свежих исходов мало, прошлый опыт мог устареть',
                  suspicious='ошибок больше, чем допускает моя же уверенность',
                  low_confidence='уверенность ниже порога')[card['why']]
    broken = f" Прежнее правило признано сломанным на эпизоде {card['segment']}." if card['segment'] else ''
    return f'Воздерживаюсь: {reason}. В тени ожидаю {side}.{broken}'


def main(argv):
    path = ':memory:'
    if argv[:1] == ['--db'] and len(argv) == 2:
        path = argv[1]
    elif argv:
        raise SystemExit(__doc__)
    m = Monitor(path)
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            op = row.pop('op')
            if op == 'decide':
                out = m.decide(**row)
            elif op == 'outcome':
                m.observe(**row)
                continue
            else:
                raise ValueError('unknown op')
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            out = dict(error=str(e), line=line.strip())
        print(encode(out), flush=True)
    m.close()


if __name__ == '__main__':
    main(sys.argv[1:])

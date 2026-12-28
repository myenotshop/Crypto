"""Synthetic radar skill monitor. Each (volume group, break direction) is separate."""
from collections import deque
import json
from brain06 import Brain, CONTINUE, STOP, PASS

def decision_side(p):
    return int(p >= 0.5)


class Monitor:
    """Advance only on resolved, non-overlapping events in original decision order."""
    threshold = 3

    def __init__(self, reset=True):
        self.reset = reset
        self.epoch = 0
        self.anchor = None
        self.window = deque(maxlen=16)
        self.conflicts = deque(maxlen=self.threshold+1)
        self.checks = [deque(maxlen=12), deque(maxlen=12)]
        self.locked_at = None
        self.alarm = None
        self.count = 0

    def forecast(self, blocked=None):
        n = len(self.window)
        p = (1 + sum(y for t,y in self.window))/(2+n)
        side = decision_side(p)
        raw = max(p,1-p)
        audit = list(self.checks[side]) if raw >= .8 else []
        m = len(audit)
        hits = sum(hit for t,q,hit in audit)
        gap = (sum(q for t,q,hit in audit) - hits)/m if m else None
        excessive = m >= 6 and gap >= .15-1e-12
        # Never increase confidence or turn a weak prediction into its opposite.
        cap = .75 if m < 6 else max(.5,(hits+1)/(m+2))
        adjusted = min(raw,cap)
        warning = sum(bad for _,bad in list(self.conflicts)[-3:]) >= 2
        if blocked:
            reason = blocked
        elif self.anchor is None:
            reason = 'relearning' if self.epoch else 'cold'
        elif warning:
            reason = 'warning'
        elif excessive:
            reason = 'overconfident'
        elif side != self.anchor or adjusted < .7:
            reason = 'weak'
        else:
            reason = 'ready'
        return dict(epoch=self.epoch, n=n, resolved=self.count, anchor=self.anchor,
                    locked_at=self.locked_at, alarm=self.alarm, warning=warning,
                    evidence=list(self.conflicts), raw_p=p,
                    corrected_p=adjusted if side else max(p,1-adjusted),
                    checked=audit, gap=gap, hits=hits, excessive=excessive,
                    reason=reason, answer=(CONTINUE if side else STOP) if reason=='ready' else PASS)

    def resolve(self, at, y, issued):
        if type(y) is not int or y not in (0,1):
            raise ValueError('binary result required')
        self.count += 1
        # Predictions made before the most recent reset belong to the old era.
        # They remain in the journal, but cannot validate the new one.
        if issued['epoch'] != self.epoch:
            return 'stale'
        p = issued['raw_p']
        q = max(p,1-p)
        if q >= .8:
            side = decision_side(p)
            self.checks[side].append((at,q,int(y == side)))
        self.window.append((at,y))
        if self.anchor is None:
            tail = list(self.window)[-8:]
            yes = sum(value for _,value in tail)
            if len(tail)==8 and (yes>=7 or yes<=1):
                self.anchor = int(yes>=7)
                self.locked_at = at
                return 'locked'
            return 'learning'
        self.conflicts.append((at,int(y != self.anchor)))
        if self.reset and sum(b for _,b in self.conflicts)>=self.threshold:
            self.alarm = dict(at=at, old=self.anchor, locked_at=self.locked_at,
                              evidence=list(self.conflicts), epoch=self.epoch)
            self.epoch += 1
            self.anchor = self.locked_at = None
            self.window.clear()
            self.conflicts.clear()
            for checks in self.checks:
                checks.clear()
            return 'alarm'
        return 'tracking'


class AwareBrain(Brain):
    """BRAIN-06 journal with a replayable per-context monitor, offline SIM only."""
    version = 'brain07/1'
    monitor_type = Monitor

    def before_save(self, card):
        card['baseline'] = {key:card[key] for key in ('answer','why','peers')}
        card['answer'] = PASS
        card['eligible'] = False
        card['monitor'] = None
        if card['group'] is None:
            return
        at = card['radar']['at']
        state = self.monitor_type()
        last = pending = None
        for t,raw,y in self.db.execute("""
            SELECT e.at,e.card,o.continued FROM episodes e LEFT JOIN outcomes o
            ON e.at=o.at AND o.received<? WHERE e.bucket=? AND e.at<? ORDER BY e.at
        """,(at,card['group'],at)):
            prev = json.loads(raw)
            if prev['side'] != card['side'] or not prev['eligible']:
                continue
            last = t
            if y is None:
                if pending is None:
                    pending = t
            elif pending is None:
                state.resolve(t,y,prev['monitor'])
        overlap = last is not None and at < last+3*self.k.M5
        card['eligible'] = not overlap
        # Never turn missing feedback into evidence against the rule.
        blocked = 'overlap' if overlap else ('awaiting' if pending is not None else None)
        report = state.forecast(blocked)
        report['first_missing'] = pending
        card.update(monitor=report, answer=report['answer'], why=report['reason'])


def explain07(card):
    r = card['monitor']
    if r is None:
        return 'Радар не подтвердил повторное ускорение. Причина — '+card['radar']['reason']+'.'
    why = dict(cold='Пока мало согласованных исходов',
               relearning='Прежняя закономерность снята. Жду новую серию',
               warning='Уже два противоречия в пределах трёх последних проверок',
               overconfident='Уверенность завышена по прошлым проверкам',
               weak='Поддержка исходного направления слишком слаба',
               awaiting='Нет исхода более раннего эпизода',
               overlap='Пересекаются интервалы наблюдений',
               ready='Есть согласие с проверяемой закономерностью')
    answer = {CONTINUE:'Ожидаю продолжения',STOP:'Не ожидаю продолжения',PASS:'Воздерживаюсь'}
    lines = [answer[card['answer']]+'. '+why[r['reason']]+'.']
    if r['alarm']:
        a = r['alarm']
        lines.append(f"Последняя тревога по эпизоду {a['at']}. Противоречий — {sum(b for _,b in a['evidence'])} из {len(a['evidence'])}.")
    if r.get('long_count',0) >= 8:
        lines.append(f"По длительной истории из {r['long_count']} оценок разрыв {r['long_gap']*100:+.1f} п.п.")
    if r['checked']:
        m = len(r['checked'])
        lines.append(f"Сильные гипотезы этой стороны проверены {m} раз, верны {r['hits']}.")
        if m>=6:
            lines.append(f"Средняя уверенность минус доля попаданий {r['gap']*100:+.1f} п.п.")
    return ' '.join(lines)

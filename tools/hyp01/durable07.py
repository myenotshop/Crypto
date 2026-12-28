"""Second experiment. Hypothesis resets and forecast reliability use separate clocks."""
from collections import deque
from brain06 import PASS, STOP, CONTINUE
from brain07 import Monitor, AwareBrain, decision_side


class LaterAlarm(Monitor):
    threshold = 4


class LongAudit(Monitor):
    def __init__(self, reset=True):
        super().__init__(reset)
        self.history = deque(maxlen=32)

    def resolve(self, at, y, issued):
        event = super().resolve(at, y, issued)
        p = issued['raw_p']
        q = max(p,1-p)
        # Even a delayed prediction from a retired regime was actually made.
        if q >= .7:
            self.history.append((at,q,int(decision_side(p)==y)))
        return event

    def forecast(self, blocked=None):
        result = super().forecast(blocked)
        p = result['raw_p']
        q = max(p,1-p)
        n = len(self.history)
        hits = sum(h for _,_,h in self.history)
        gap = (sum(c for _,c,_ in self.history)-hits)/n if n else None
        long_warning = n>=8 and gap >= .15-1e-12
        recent_cap = max(.5, (hits+8*q)/(n+8)) if n>=8 else .75
        adjusted = min(q,recent_cap)
        side = decision_side(p)
        excessive = result['excessive'] or long_warning
        reason = result['reason']
        if not blocked and self.anchor is not None and not result['warning']:
            if excessive:
                reason = 'overconfident'
            elif side != self.anchor or adjusted < .7:
                reason = 'weak'
            else:
                reason = 'ready'
        choice = (CONTINUE if side else STOP) if reason=='ready' else PASS
        result.update(answer=choice,reason=reason,long_count=n,long_hits=hits,
                      long_gap=gap, long_warning=long_warning, excessive=excessive,
                      corrected_p=adjusted if side else max(p,1-adjusted))
        return result


class Durable(LongAudit):
    threshold = 4


class DurableBrain(AwareBrain):
    version = 'brain07/2'
    monitor_type = Durable

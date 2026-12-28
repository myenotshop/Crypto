"""Finite-horizon late-receipt revision of BRAIN-07 budget, synthetic audit only.

At decision tick t, mature positions satisfy i+grace <= t and a receipt is
visible only if received_at < t. Recompute in position order, never the order
of receipt. Unknown imputations are only evidence lower bounds, not successes.
A prior emitted snapshot is immutable. One fixed claim and one fixed cutoff.
"""
from dataclasses import dataclass
from budget07 import Budget, validate


@dataclass(frozen=True)
class Snapshot:
    tick: int
    due: int
    observed: int
    hits: int
    unknown: int
    mixture: float
    max_mixture: float
    first_alert_tick: int | None
    first_alert_position: int | None


class RevisedAudit:
    def __init__(self, horizon=80, grace=5, p0=.8, alts=(.65,.5,.1), alpha=.05):
        validate(horizon,p0,alts,alpha)
        if type(grace) is not int or grace < 1:
            raise ValueError("invalid grace")
        self._config=(horizon,p0,alts,alpha)
        self._grace=grace
        self._cutoff=horizon-1+grace
        self._clock=-1
        self._receipts={}
        self._rows={}
        self._budget=Budget(*self._config)
        self._first_tick=self._first_position=None
        self._max=1.

    @property
    def cutoff(self):
        return self._cutoff

    def _time(self,t):
        if type(t) is not int or not 0<=t<=self.cutoff:
            raise ValueError("tick outside declared observation window")
        if t<self._clock:
            raise ValueError("backdated tick")

    def receive(self,position,at,outcome):
        if (type(position) is not int or not 0<=position<self._config[0]
            or type(at) is not int or not position<at<=self.cutoff
            or type(outcome) is not int or outcome not in (0,1)):
            raise ValueError("invalid receipt")
        if position in self._receipts:
            if self._receipts[position]!=(at,outcome):
                raise ValueError("conflicting receipt")
            return False
        self._time(at)
        self._receipts[position]=(at,outcome)
        self._clock=at
        return True

    def history(self):
        return tuple(self._rows.values())

    def advance(self,t):
        self._time(t)
        if t in self._rows:
            return self._rows[t]
        self._clock=t
        due=max(0,min(self._config[0],t-self._grace+1))
        values=tuple(self._receipts[i][1] if i in self._receipts and
                     self._receipts[i][0]<t else None for i in range(due))
        budget=self._budget
        old=budget.history()
        # No reordering or re-imputation by delivery sequence. If any matured
        # label changed from unknown to known, replay exactly this fixed claim.
        if any(row.outcome!=values[i] for i,row in enumerate(old)):
            budget=Budget(*self._config)
            self._budget=budget
            self._max=1.
        for i in range(len(budget.hist),due):
            row=budget.append(i,values[i])
            self._max=max(self._max,row.mixture)
        if budget.first_alert is not None and self._first_tick is None:
            self._first_tick=t
            self._first_position=budget.first_alert
        row=Snapshot(t,due,budget.observed,budget.hits,budget.unknown,
                     budget.hist[-1].mixture if due else 1.,self._max,
                     self._first_tick,self._first_position)
        self._rows[t]=row
        return row

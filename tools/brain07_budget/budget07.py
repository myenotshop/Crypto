"""One fixed-claim, finite-horizon audit, not a forecasting or trading engine."""
from dataclasses import dataclass
from math import fsum, isfinite


def validate(horizon, p0, alts, alpha):
    if type(horizon) is not int or not 1 <= horizon <= 160:
        raise ValueError("horizon outside supported bound")
    if type(p0) not in (float,int) or not 0 < p0 < 1:
        raise ValueError("invalid p0")
    if not isinstance(alts, tuple) or not alts or len(set(alts)) != len(alts) or any(
        type(q) not in (float,int) or not isfinite(q) or not 0 < q < p0 for q in alts):
        raise ValueError("alternatives must be distinct and below null")
    if type(alpha) not in (float,int) or not 0 < alpha < 1:
        raise ValueError("invalid alpha")


@dataclass(frozen=True)
class Evidence:
    position: int
    outcome: int | None
    observed: int
    hits: int
    unknown: int
    mixture: float
    alert: bool


class Budget:
    """Fixed mixture of start/alternative likelihoods; one claim, never resets.

    Unknown is conservatively imputed as support solely for evidence, not hit counts.
    No claim validity implied by a low score. Conditional-null bound is mathematical,
    not a market calibration statement.
    """
    def __init__(self, horizon=80, p0=.8, alts=(.65,.5,.1), alpha=.05):
        validate(horizon,p0,alts,alpha)
        self.horizon,self.p0,self.alts,self.alpha=horizon,p0,alts,alpha
        self.weights=(1.,) if horizon==1 else (.5,)+(.5/(horizon-1),)*(horizon-1)
        self.active=[0.]*len(alts)
        self.future=1.; self.hist=[]; self.first_alert=None
        self.observed=self.hits=self.unknown=0

    def append(self, position, outcome):
        if type(position) is not int or position != len(self.hist) or position >= self.horizon:
            raise ValueError("position not next or exhausted")
        if outcome is not None and (type(outcome) is not int or outcome not in (0,1)):
            raise ValueError("invalid outcome")
        if outcome is None:
            self.unknown+=1
        else:
            self.observed+=1; self.hits+=outcome
        # Sum components with identical alternative using linear recurrence:
        # activate its fixed start weight then multiply existing wealth.
        w=self.weights[position]
        self.future=fsum(self.weights[position+1:])
        y=1 if outcome is None else outcome
        for i,q in enumerate(self.alts):
            f=q/self.p0 if y else (1-q)/(1-self.p0)
            self.active[i]=(self.active[i]+w/len(self.alts))*f
        mix=fsum([self.future,*self.active])
        if self.first_alert is None and mix >= 1/self.alpha:
            self.first_alert=position
        row=Evidence(position,outcome,self.observed,self.hits,self.unknown,mix,self.first_alert is not None)
        self.hist.append(row)
        return row

    def history(self):
        return tuple(self.hist)


class DeadlineAudit:
    """Finalized in decision order at fixed position+grace; receive at deadline too late.

    All operations use monotonically increasing decision ticks. Late labels never
    revise historical evidence. The caller stores raw events and must prove identity.
    """
    def __init__(self, horizon=80, grace=5, **kw):
        if type(grace) is not int or grace < 1:
            raise ValueError("invalid grace")
        self.budget=Budget(horizon,**kw)
        self.grace,self.clock=grace,-1
        self.pending={}; self.receipts={}; self.late=0

    def _time(self,t):
        if type(t) is not int or t < self.clock or t < 0:
            raise ValueError("non-monotone tick")

    def advance(self,t):
        self._time(t)
        self.clock=t
        while len(self.budget.hist)<self.budget.horizon:
            i=len(self.budget.hist)
            if i+self.grace>t:break
            self.budget.append(i,self.pending.pop(i,None))
        return self.budget.history()

    def receive(self,position,at,outcome):
        # Validate entire event before modifying any state; exact repeat is idempotent.
        self._time(at)
        if (type(position) is not int or not 0<=position<self.budget.horizon
            or at<=position or type(outcome) is not int or outcome not in (0,1)):
            raise ValueError("invalid receipt or outcome before decision")
        if position in self.receipts:
            if self.receipts[position]!=(at,outcome):
                raise ValueError("conflicting receipt")
            return False
        self.advance(at)
        self.receipts[position]=(at,outcome)
        if position<len(self.budget.hist):
            self.late+=1
            return False
        self.pending[position]=outcome
        return True


def reset_reference(values, p0=.8,q=.5,h=50):
    """Illustrative unbudgeted reset heuristic; not full FROZEN07."""
    score=1.
    for i,v in enumerate(values):
        y=1 if v is None else v
        score=max(score,1.)*(q/p0 if y else (1-q)/(1-p0))
        if score>=h:return i
    return None

"""Exact finite-cohort bounds for binary precommitted predictions.
No policy, trading, market data or external I/O. Confidence is in thousandths.
Use separately for published cards and any explicitly frozen shadow cohort.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from collections import defaultdict

@dataclass(frozen=True)
class Card:
    id: str
    context: str
    at: int
    due: int
    answer: int | None
    confidence: int | None

@dataclass(frozen=True)
class Outcome:
    id: str
    received: int
    y: int

def validate_card(c):
    if not isinstance(c.id,str) or not c.id or not isinstance(c.context,str) or not c.context:
        raise ValueError('invalid identity')
    if type(c.at) is not int or type(c.due) is not int or c.due<=c.at:
        raise ValueError('invalid clock')
    if c.answer is None:
        if c.confidence is not None: raise ValueError('held card has no published confidence')
    elif type(c.answer) is not int or c.answer not in (0,1) or type(c.confidence) is not int or not 500<=c.confidence<=1000:
        raise ValueError('invalid published answer/confidence')

def unique_cards(cards):
    indexed={}
    for c in cards:
        validate_card(c)
        if c.id in indexed and indexed[c.id]!=c: raise ValueError('conflicting precommitted card')
        indexed[c.id]=c
    return indexed

def known_before(indexed,observations,as_of):
    seen={}
    for o in observations:
        # The timestamp must be interpretable, but no later payload can
        # invalidate or alter an earlier as-of audit.
        if type(o.received) is not int: raise ValueError('invalid arrival clock')
        if o.received>=as_of: continue
        if o.id not in indexed: raise ValueError('orphan outcome')
        if o.received<indexed[o.id].due or type(o.y) is not int or o.y not in (0,1):
            raise ValueError('invalid outcome')
        if o.id in seen and seen[o.id]!=o: raise ValueError('conflicting outcome')
        seen[o.id]=o
    return seen

def summarize(cards,known,threshold=F(15,100)):
    n=len(cards)
    issued=[c for c in cards if c.answer is not None]
    m=len(issued)
    observed=[c for c in issued if c.id in known]
    k=len(observed)
    hits=sum(c.answer==known[c.id].y for c in observed)
    miss=m-k
    confidence=sum((F(c.confidence,1000) for c in issued),F(0))
    loss_known=sum(((F(c.confidence,1000)-int(c.answer==known[c.id].y))**2 for c in observed),F(0))
    remaining=[F(c.confidence,1000) for c in issued if c.id not in known]
    minloss=sum(((1-q)**2 for q in remaining),F(0))
    maxloss=sum((q*q for q in remaining),F(0))
    if m:
        accuracy=(F(hits,m),F(hits+miss,m))
        gap=(confidence/m-accuracy[1],confidence/m-accuracy[0])
        brier=((loss_known+minloss)/m,(loss_known+maxloss)/m)
        status='proved_excess' if gap[0]>=threshold else 'excluded_excess' if gap[1]<threshold else 'undetermined'
    else:
        accuracy=gap=brier=None;status='no_published'
    return dict(total=n,published=m,held=n-m,known_published=k,unknown_published=miss,
                known_held=sum(c.id in known for c in cards if c.answer is None),hits_known=hits,
                observed_accuracy=F(hits,k) if k else None,
                full_accuracy=accuracy,avg_confidence=confidence/m if m else None,gap=gap,brier=brier,status=status)

def audit(cards,observations,cohort_at,as_of,threshold=F(15,100)):
    """Freeze membership by due < cohort_at (even if label missing); disclose at as_of.
    No missing-at-random assumption. Exact partial identification, not sampling CI.
    Later audit of same cohort must only narrow intervals under immutable observations.
    """
    if type(cohort_at) is not int or type(as_of) is not int or as_of<cohort_at or not 0<=threshold<=1:
        raise ValueError('invalid cuts/threshold')
    indexed=unique_cards(cards)
    known=known_before(indexed,observations,as_of)
    cohort=[c for c in indexed.values() if c.due<cohort_at]
    groups=defaultdict(list)
    for c in cohort: groups[c.context].append(c)
    result={'all':summarize(cohort,known,threshold),'contexts':{}}
    for ctx,rows in sorted(groups.items()):
        bins=defaultdict(list)
        for c in rows:
            if c.answer is not None: bins[min(c.confidence//50,19)].append(c)
        result['contexts'][ctx]={'all':summarize(rows,known,threshold),
            'bins':{i:summarize(cs,known,threshold) for i,cs in sorted(bins.items())}}
    return result

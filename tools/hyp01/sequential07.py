"""Single-start diagnostic for an unresolved gap. No change to the policy."""
import json
from math import log
from delivery07 import delivery


def first_cross(anchor, outcomes):
    """One fixed start. Unseen outcomes get the minimum possible multiplier."""
    if anchor not in (0,1):
        raise ValueError('frozen direction required')
    score = 0.
    for n, y in enumerate(outcomes, 1):
        if y not in (None,0,1):
            raise ValueError('binary or absent outcome required')
        score += log(1.8) if y is not None and y != anchor else log(.2)
        if score >= log(20):
            return n
    return None


def check_gap(brain, at):
    """Return supporting times only. Decisions and public confidence stay unchanged."""
    view = delivery(brain, at)
    if view.get('feedback') != 'overdue':
        return view
    card = brain.recall(at)
    direction = card['monitor']['anchor']
    if direction is None:
        return view
    rows = brain.db.execute("""
        SELECT e.at, e.card, o.continued FROM episodes e LEFT JOIN outcomes o
        ON e.at=o.at AND o.received<? WHERE e.bucket=? AND e.at>? AND e.at<?
        ORDER BY e.at
    """, (at, card['group'], view['first_missing'], at-3*brain.k.M5))
    def relevant():
        for t, raw, result in rows:
            prev = json.loads(raw)
            if prev['eligible'] and prev['side']==card['side']:
                yield t,result
    evidence = list(relevant())
    n = first_cross(direction,(y for _,y in evidence))
    view.update(review=n is not None, after_gap=len(evidence),
                support=evidence[:n] if n is not None else [])
    return view

"""Read-only lower and upper bounds against a frozen prior, never a prediction."""
from collections import deque
import json
from delivery07 import delivery


def bounds(anchor, results):
    window = tuple(results)
    if len(window) != 5 or anchor not in (0, 1) or any(y not in (0, 1, None) for y in window):
        raise ValueError('requires one frozen direction and five mature slots')
    lo = sum(y is not None and y != anchor for y in window)
    hi = lo + window.count(None)
    return dict(min_conflicts=lo, max_conflicts=hi,
                status='conflict' if lo >= 4 else 'uncertain' if hi >= 4 else 'below')


def inspect_gap(brain, at):
    """Condition on the original anchor. No hindsight about the missing result."""
    view = delivery(brain, at)
    card = brain.recall(at)
    if view.get('feedback') != 'overdue':
        return view
    anchor = card['monitor']['anchor']
    if anchor is None:
        return dict(view, shadow={'status':'no_anchor'})
    rows = brain.db.execute("""
        SELECT e.at,e.card,o.continued FROM episodes e LEFT JOIN outcomes o
        ON e.at=o.at AND o.received<? WHERE e.bucket=? AND e.at>=? AND e.at<?
        ORDER BY e.at
    """, (at, card['group'], view['first_missing'], at-3*brain.k.M5))
    mature = deque(maxlen=5)
    for t, raw, y in rows:
        previous = json.loads(raw)
        if previous['eligible'] and previous['side'] == card['side']:
            mature.append((t,y))
    shadow = dict(anchor=anchor, times=[t for t,y in mature], status='short')
    if len(mature) == 5:
        shadow.update(bounds(anchor, (y for t,y in mature)))
    return dict(view, shadow=shadow)


def note(view):
    s = view.get('shadow',{})
    if s.get('status') == 'conflict':
        return (f"Как минимум {s['min_conflicts']} из 5 исходов против прежнего правила. "
                "Это повод перепроверить его. Прогноз остаётся на паузе.")
    if s.get('status') == 'uncertain':
        return (f"Против прежнего правила от {s['min_conflicts']} до {s['max_conflicts']} "
                "исходов из 5. Для вывода не хватает данных.")
    return ''

"""Read-only, as-of feedback diagnostics for the BRAIN-07/3 synthetic journal."""
import json
from brain06 import PASS


def delivery(brain, at):
    """Report only what was available before the stored decision, even on replay."""
    card = brain.recall(at)
    r = card['monitor']
    answer = card['answer']
    public = dict(answer=answer, confidence=None, reason=card['why'])
    if r is None:
        return public
    if answer != PASS:
        p = r['corrected_p']
        public['confidence'] = max(p, 1-p)
    first = r['first_missing']
    public.update(first_missing=first, waiting=0, overdue=0, queued=0,
                  age_past_due=0, feedback='clear')
    if first is None:
        return public
    if answer != PASS:
        raise ValueError('prediction issued across feedback gap')
    horizon = 3 * brain.k.M5
    rows = brain.db.execute("""
        SELECT e.at,e.card,o.received FROM episodes e LEFT JOIN outcomes o
        ON e.at=o.at AND o.received<? WHERE e.bucket=? AND e.at>=? AND e.at<?
        ORDER BY e.at
    """, (at, card['group'], first, at))
    for t, raw, received in rows:
        prev = json.loads(raw)
        if not prev['eligible'] or prev['side'] != card['side']:
            continue
        if received is not None:
            public['queued'] += 1
        else:
            public['waiting'] += 1
            public['overdue'] += int(at > t+horizon)
    public['age_past_due'] = max(0, at-first-horizon)
    public['feedback'] = 'overdue' if public['overdue'] else 'pending'
    return public


def describe(report, k):
    if report.get('feedback') == 'overdue':
        return (f"Воздерживаюсь. Просрочено исходов: {report['overdue']}. "
                f"Первый задержан на {report['age_past_due']//k.MIN} мин. "
                f"За пропуском ждут очереди ещё {report['queued']} полученных. "
                "По этой задержке нельзя судить, что правило перестало работать.")
    if report.get('feedback') == 'pending':
        return "Воздерживаюсь. Срок проверки ещё не прошёл."
    if report['confidence'] is None:
        return f"Воздерживаюсь. Причина: {report['reason']}."
    return f"{report['answer']} · оценка модели {report['confidence']:.1%}."

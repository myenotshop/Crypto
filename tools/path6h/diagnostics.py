"""Secondary checks only. Never choose the primary rule after seeing results."""
from collections import Counter, defaultdict
from datetime import date,timedelta
from fractions import Fraction
from math import isclose

DAY = 86400000
EPOCH = date(1970,1,1)


def iso(d):
    return (EPOCH+timedelta(days=d)).isoformat()


def diagnostics(result):
    rows = [e for e in result['events'] if e['status']=='narrow_range']
    group = result['groups']['narrow_range']
    blocks = defaultdict(list)
    pair_ids = []
    contrasts = []
    no_recent = []
    full_only = []
    recent = unknown = missing = 0
    for e in rows:
        controls, hits, prior = e['controls'],e['control_hits'],e['control_recent_signal']
        if not len(controls)==len(hits)==len(prior):
            raise ValueError('разная длина полей контроля')
        if len(set(controls))!=len(controls) or e['symbol'] in controls:
            raise ValueError('повтор или собственный контроль')
        known = [int(x) for x in hits if x is not None]
        recent += sum(prior)
        unknown += len(hits)-len(known)
        missing += int(bool(controls) and not known)
        if not e['path'] or not known:
            if e['diff'] is not None:
                raise ValueError('нет пары для сравнения')
            continue
        event = int(e['path']['touched'])
        delta = Fraction(event) - Fraction(sum(known),len(known))
        if delta != e['diff']:
            raise ValueError('разница события не совпала')
        blocks[e['T']//DAY].append(delta)
        contrasts.append(delta)
        pair_ids.extend((e['T'],c) for c in controls)
        if len(known)==len(hits):
            full_only.append(delta)
        clean = [int(h) for h,r in zip(hits,prior) if h is not None and not r]
        if clean:
            no_recent.append(event-Fraction(sum(clean),len(clean)))
    def point(values):
        return dict(n=len(values),pp=float(100*sum(values)/len(values)) if values else None)
    n = len(contrasts)
    if n!=group['pairs'] or len(blocks)!=group['days']:
        raise ValueError('число сравнений не совпало')
    if n and not isclose(point(contrasts)['pp'],group['effect_pp'],abs_tol=1e-12):
        raise ValueError('среднее не совпало')
    total = sum(contrasts)
    daily = {}
    for day,values in sorted(blocks.items()):
        remaining = n-len(values)
        daily[iso(day)] = dict(**point(values),without_pp=(
            float(100*(total-sum(values))/remaining) if remaining else None))
    # Remove both calendar dates together, including any signal window that overlaps them.
    left = (date(2025,10,10)-EPOCH).days*DAY
    right = left+2*DAY
    stress = None
    if any(left<=e['T']<right for e in rows):
        stress = point([e['diff'] for e in rows if e['diff'] is not None
                        and (e['T']+361*60000<=left or e['T']>=right)])
    uses = Counter(pair_ids)
    return dict(days=daily,exclude_stress_windows=stress,
                no_recent_signal=point(no_recent),
                complete_controls=point(full_only), control_slots=sum(len(e['controls']) for e in rows),
                recent_slots=recent, unknown_slots=unknown,all_controls_missing=missing,
                paired_control_slots=len(pair_ids),unique_paired_controls=len(uses),
                max_control_reuse=max(uses.values(),default=0))

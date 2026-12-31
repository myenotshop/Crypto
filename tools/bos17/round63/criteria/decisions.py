"""Прототип В64. Сравнение уже нормализованных решений без выставления допуска."""
from collections import Counter

def conflicting(xs):
    kinds={x[0] for x in xs}
    return len(kinds)>1 and bool(kinds & {'NONE','WAIT'})

def single(key,first,added):
    # Frozen first and extras; never infer order from a bag of submitted points.
    if first is None:
        if added: raise ValueError('нет первого решения')
        return 0,0,1,0
    if conflicting([first,*added]):
        return 0,1,0,len(added)-1
    return (1,0,0,len(added)) if key==first else (0,1,0,len(added))

def unordered(keys,submitted,finished):
    # Point keys are (kind, direction, tf, point, confirm, price-in-ticks).
    if not finished: raise ValueError('разметка не завершена')
    if not keys:
        raise ValueError('для пустого участка нужен явный эталон NONE')
    if len(set(keys))!=len(keys): raise ValueError('повтор в эталоне')
    if any(k[0] in ('NONE','WAIT') for k in keys):
        if len(keys)!=1: raise ValueError('неоднозначный эталон')
        if not submitted: return 0,0,1,0
        match=int(all(k==keys[0] for k in submitted))
        return match,1-match,0,len(submitted)-1
    if any(k[0] in ('NONE','WAIT') for k in submitted):
        if len(submitted)==1: return 0,0,len(keys),0
        raise ValueError('противоречивый набор, требуется ручная проверка')
    a,b=Counter(keys),Counter(submitted)
    exact=a&b
    # A duplicate of an exact match is extra even when another HL is missing.
    spare=sum((b-exact)[k] for k in exact)
    missing=Counter(k[:2] for k in (a-exact).elements())
    wrong=Counter(k[:2] for k in (b-exact).elements() if k not in exact)
    replaced=sum((missing&wrong).values())
    return sum(exact.values()),replaced,sum(missing.values())-replaced,spare+sum(wrong.values())-replaced

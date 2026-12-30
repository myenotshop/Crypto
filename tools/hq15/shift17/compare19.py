"""Isolated synthetic checks; no orders, application changes, data acquisition or replay."""
from pathlib import Path
import sys,copy,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from groups18 import groups,t
if not __debug__:raise RuntimeError('assertions required')

def preflight(items):
    items=tuple(items)
    if not items:raise ValueError('empty input')
    # The legacy ranking accepts unlike measurements. Never call it in this guard.
    seen=set();timing={};resolution=None
    eligible={};excluded={};dimensions=set()
    for item in items:
        selected=t.c.select(item)
        sid=item.snapshot['id']
        if sid in seen:raise ValueError('repeated snapshot')
        seen.add(sid)
        step=t.c.integer(item.resolution_ms,1)
        if resolution not in (None,step) or item.decision_ms%step:raise ValueError('time resolution')
        resolution=step
        seq=item.sequence
        if seq is not None:t.c.integer(seq)
        orders=timing.setdefault(item.decision_ms,set())
        if orders and (None in orders or seq is None or seq in orders):raise ValueError('sequence required')
        orders.add(seq)
        for row in item.snapshot['candidates']:
            name=row['symbol']
            key=sid,name
            issue,price,oi=selected[key]
            if issue:
                excluded[key]=issue
                continue
            if name.strip()!=name:raise ValueError('symbol format')
            meta=row['inputs']['oi']
            # New fixture fields only. A live contract would have to validate them.
            if meta.get('instrument')!=name:raise ValueError('unbound instrument')
            values=tuple(meta.get(k) for k in ('source','unit','measure'))
            if any(type(v) is not str or not v or v!=v.strip() for v in values):
                raise ValueError('unknown dimensions')
            dimensions.add(values)
            eligible.setdefault((sid,oi),[]).append(name)
    if len(dimensions)>1:raise ValueError('incomparable inputs')
    return ({k:tuple(sorted(v)) for k,v in eligible.items() if len(v)>1},
            sorted(k for k,v in timing.items() if len(v)>1),excluded)

def batch(key,values,seq=0,offset=0,step=1):
    b=t.sample(key,seq,step,1800000000000+offset*step)
    cand=b.snapshot['candidates']
    template=cand[0]
    cand.clear()
    for j,(name,val) in enumerate(values.items()):
        r=copy.deepcopy(template)
        r['symbol']=name
        r['inputs']['price']['value']=10+j
        r['inputs']['oi'].update(value=val,source='demo',unit='usd',measure='notional',instrument=name)
        cand.append(r)
    return b

def reject(items,reason):
    try:preflight(items)
    except ValueError as e:assert reason in str(e),str(e)
    else:raise AssertionError(reason)

for step in (1,1000):
    xs=[batch(chr(97+i),{'X':5,'Y':5.0,'Z':5,'J':5.2,'K':5.4,'L':2**53,'M':2**53+1},s,k,step)
        for i,(s,k) in enumerate([(9,0),(2,0),(5,0),(1,1),(5,2),(1,2),(0,3),(2,3)])]
    saved=copy.deepcopy(xs)
    expected={(q.snapshot['id'],5):('X','Y','Z') for q in xs}
    stamps=[xs[i].decision_ms for i in (0,4,6)]
    for seq in (xs,xs[::-1],xs[::2]+xs[1::2]):
        assert groups(seq)==(expected,stamps)
        assert preflight(iter(seq))==(expected,stamps,{})
    assert saved==xs
    reject([xs[0],t.replace(xs[1],sequence=None)],'sequence required')
    reject([xs[1],t.replace(xs[2],sequence=2)],'sequence required')
    for reason in ('oi_unavailable','oi_stale','price_unavailable','price_stale','revoked'):
        a=batch('a',dict.fromkeys('ABYZ',12),step=step)
        if reason=='revoked':a=t.replace(a,revoked=frozenset('AB'))
        else:
            field,state=reason.split('_')
            for r in a.snapshot['candidates'][:2]:
                if state=='stale':r['inputs'][field]['event_ms']-=7000
                else:r['inputs'][field]['verified_ms']+=1
        for new in (12,999,0):
            for r in a.snapshot['candidates'][:2]:
                r['inputs']['oi'].update(value=new,source='other'+str(new),unit=None,instrument='wrong')
            result=({('a',12):('Y','Z')},[],{('a',x):reason for x in 'AB'})
            assert preflight([a])==result
            assert groups([a])==result[:2]
    for oi in (2,3):
        for k in ('source','unit','measure','instrument'):
            b=batch('a',{'A':2,'B':oi},step=step)
            meta=b.snapshot['candidates'][0]['inputs']['oi']
            meta[k]='other'
            reject([b],'instrument' if k=='instrument' else 'incomparable')
            del meta[k]
            reject([b],'instrument' if k=='instrument' else 'unknown')
    reject([t.sample('missing',None,step)],'instrument')
    assert preflight([batch('a',{'X':0,'Y':0},step=step)])[0]=={('a',0):('X','Y')}
    print(step,'ms: multiway ties, three duplicate timestamps, invalid order, ineligible pairs, hidden-field changes, unlike dimensions and unbound instrument checked')

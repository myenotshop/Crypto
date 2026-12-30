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
    eligible={};excluded={};status={}
    for item in items:
        dimensions=set()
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
            if set(row['inputs'])!={'price','oi'}:raise ValueError('unknown input field')
            meta=row['inputs']['oi']
            # New fixture fields only. A live contract would have to validate them.
            if meta.get('instrument')!=name:raise ValueError('unbound instrument')
            values=tuple(meta.get(k) for k in ('source','unit','measure'))
            if any(type(v) is not str or not v or v!=v.strip() for v in values):
                raise ValueError('unknown dimensions')
            if values[1:] not in (('usd','notional'),('coin','quantity')):
                raise ValueError('unrecognised OI unit or measure')
            rawprice=row['inputs']['price']
            if rawprice.get('instrument')!=name or rawprice.get('unit')!='usd_cent':
                raise ValueError('price units or instrument')
            if rawprice.get('source')!=values[0]:raise ValueError('price source')
            required={'source','unit','instrument','event_ms','available_ms','verified_ms','value'}
            if set(meta)!=required|{'measure'} or set(rawprice)!=required:
                raise ValueError('unknown input field')
            dimensions.add((values,meta['event_ms']))
            eligible.setdefault((sid,oi),[]).append(name)
        if len(dimensions)>1:raise ValueError('incomparable inputs')
        status[sid]='eligible' if dimensions else 'no_eligible_candidates'
    return ({k:tuple(sorted(v)) for k,v in eligible.items() if len(v)>1},
            sorted(k for k,v in timing.items() if len(v)>1),excluded,status)

def batch(key,values,seq=0,offset=0,step=1):
    b=t.sample(key,seq,step,1800000000000+offset*step)
    cand=b.snapshot['candidates']
    template=cand[0]
    cand.clear()
    for j,(name,val) in enumerate(values.items()):
        r=copy.deepcopy(template)
        r['symbol']=name
        r['inputs']['price'].update(value=10+j,source='demo',unit='usd_cent',instrument=name)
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
        assert preflight(iter(seq))==(expected,stamps,{},{x.snapshot['id']:'eligible' for x in xs})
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
            assert preflight([a])[:3]==result
            assert groups([a])==result[:2]
    for oi in (2,3):
        for k in ('source','unit','measure','instrument'):
            b=batch('a',{'A':2,'B':oi},step=step)
            meta=b.snapshot['candidates'][0]['inputs']['oi']
            meta[k]='other'
            reject([b],dict(source='price source',instrument='instrument',unit='unrecognised',measure='unrecognised')[k])
            del meta[k]
            reject([b],'instrument' if k=='instrument' else 'unknown')
    reject([t.sample('missing',None,step)],'instrument')
    assert preflight([batch('a',{'X':0,'Y':0},step=step)])[0]=={('a',0):('X','Y')}
    print(step,'ms: multiway ties, three duplicate timestamps, invalid order, ineligible pairs, hidden-field changes, unlike dimensions and unbound instrument checked')

b=batch('p',{'X':5,'Y':5})
reject([],'empty')
reject([b,b],'repeated')
reject([b,t.replace(batch('q',{'Z':1}),resolution_ms=1000)],'resolution')
reject([t.replace(b,sequence=True)],'integer')
reject([batch('p',{'X ':1})],'format')
for k,v,error in [('price',{'unit':'btc'},'price units'),('oi',{'unit':7},'unknown'),
                   ('oi',{'unit':''},'unknown'),('oi',{'scale':1000},'unknown input'),
                   ('price',{'scale':100},'unknown input'),('oi',{'source':'extra'},'price source')]:
    plan=copy.deepcopy(b)
    plan.snapshot['candidates'][0]['inputs'][k].update(v)
    reject([plan],error)
plan=copy.deepcopy(b)
plan.snapshot['candidates'][0]['inputs']['oi']['event_ms']-=5000
reject([plan],'incomparable')
assert preflight([t.replace(b,revoked=frozenset('XY'))])[3]=={'p':'no_eligible_candidates'}
plan=batch('q',{'X':900},offset=1)
plan.snapshot['candidates'][0]['inputs']['oi'].update(unit='coin',measure='quantity')
assert preflight([b,plan])[3]=={'p':'eligible','q':'eligible'}
b.snapshot['candidates'][1]['inputs']['oi'].update(unit='coin',measure='quantity')
reject([b],'incomparable')
print('additional controls passed: unknown price unit/scale, invalid times and inputs, explicit empty status, within-snapshot comparability')

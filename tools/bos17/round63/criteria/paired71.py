"""Teacher-side comparison of closed, compound items. Does not run a pupil."""
import json
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
from check import FRAMES, require, fields, instant, normalized, parse, string, decimal
from first69 import review

def encode(v):
    return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()

def digest(v):
    return sha256(encode(v)).hexdigest()

def seal_first(session,item,before,first):
    return digest([string(session),string(item),string(before),first])

def frame(case,tf,right):
    v=instant(case['visible'])
    end=instant(right)
    require(tf in FRAMES and v%FRAMES[tf]==0,'period')
    # Only completed bars. Time coordinates refer to opening instants.
    last=end-end%FRAMES[tf]
    require(v<last,'no completed bar')
    return dict(case,tf=tf,end=datetime.fromtimestamp(last,timezone.utc).isoformat())

def mark(m,c):
    label,tf,point,confirm,units=normalized(m,c,True)
    if label in ('WAIT','NONE'):
        require(point is None and confirm is None and units is None,'unexpected mark')
    return [label,tf,point,confirm,None if units is None else int(units)]

def anchor(m,c):
    fields(m,'open price')
    t=instant(m['open'])
    price=decimal(m['price'])/decimal(c['tick'])
    require(price.denominator==1 and price>0 and t%FRAMES[c['tf']]==0 and
            instant(c['visible'])<=t<instant(c['end']),'invalid anchor')
    return t,int(price)

def compound(c,answer):
    k=c['skill']
    if k==9:
        if 'wait' in answer:
            fields(answer,'wait')
            return ['WAIT',string(answer['wait'])]
        fields(answer,'origin peak pullback part whole')
        a,b,d=[anchor(answer[x],c) for x in ['origin','peak','pullback']]
        require(a[0]<b[0]<d[0] and b[1]!=a[1],'anchor order')
        # Q9: deepest retracement reached within the evaluated interval.
        require(d[0]>=instant(c['start']),'retracement before evaluated interval')
        require(type(answer['part']) is int and type(answer['whole']) is int and answer['whole']>0,'fraction')
        ratio=Fraction(b[1]-d[1],b[1]-a[1])
        require(ratio>=0 and ratio==Fraction(answer['part'],answer['whole']),'wrong depth')
        return [a,b,d,ratio.numerator,ratio.denominator]
    if k==10:
        fields(answer,'first later')
        require(instant(c['start'])<instant(c['before'])<instant(c['end']) and
                instant(c['before'])%FRAMES[c['tf']]==0,'invalid first cut')
        return [mark(answer['first'],frame(c,c['tf'],c['before'])),mark(answer['later'],c)]
    if k==12:
        fields(answer,'periods conclusion')
        periods=c['periods']
        require(isinstance(periods,list) and len(set(periods))==len(periods)>=2 and
                c['tf'] in periods and type(answer['periods']) is dict and
                set(answer['periods'])==set(periods),'periods')
        return [sorted((tf,mark(answer['periods'][tf],frame(c,tf,c['end']))) for tf in periods),
                string(answer['conclusion'])]
    raise ValueError('unsupported skill')

def as_mark(case,answer,strict):
    if answer is None and not strict:return None
    try:
        require(isinstance(answer,dict),'format')
        tag='bundle-'+digest(compound(case,answer))
    except (TypeError,ValueError,OverflowError,KeyError):
        if strict: raise
        tag='invalid-answer'
    return dict(label=tag,tf=case['tf'])

def assess(pbytes,ph,lbytes,lh,seals,sh):
    # Receipts must be supplied by the separate recorder, not by the student.
    for data,h in [(pbytes,ph),(lbytes,lh),(seals,sh)]:
        require(sha256(data).hexdigest()==h,'digest')
    plan,log,proof=parse(pbytes),parse(lbytes),parse(seals)
    fields(proof,'session locked')
    require(type(proof['locked']) is dict,'seals')
    entries={r['id']:r for r in log}
    require(len(entries)==len(log),'duplicate log')
    expected=set()
    for c in plan['cases']:
        k=c['skill']
        if k not in (9,10,12):continue
        i=c['id']
        require(i in entries,'missing record')
        r=entries[i]
        if k==10:
            expected.add(i)
            pair=r['first']
            if pair is not None:fields(pair,'first later')
            want=seal_first(proof['session'],i,c['before'],None if pair is None else pair['first'])
            require(proof['locked'].get(i)==want,'first response changed or absent receipt')
        for teacher in c['reviews']:
            if 'expected' in teacher:
                teacher['expected']=as_mark(c,teacher['expected'],True)
        r['first']=as_mark(c,r['first'],False)
        require(isinstance(r['extra'],list) and None not in r['extra'],'extra')
        r['extra']=[as_mark(c,x,False) for x in r['extra']]
        if k==10:del c['before']
        if k==12:del c['periods']
    require(set(proof['locked'])==expected,'foreign seal')
    p,l=encode(plan),encode(log)
    result=review(p,sha256(p).hexdigest(),l,sha256(l).hexdigest())
    result.update(plan=ph,log=lh,seals=sh,adapter='paired71')
    return result

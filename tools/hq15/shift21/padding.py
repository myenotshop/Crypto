"""Construct attainable JSON lengths by adding ordinary or escaped characters to existing responses."""
import sys,contextlib,io,runpy,json,collections
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    g=runpy.run_path(str(Path(__file__).with_name('one_gap.py')))
fast,reader,r=g['fast'],g['reader'],g['r']
from bundle import address
fields=('rules','gaps','observations')
def add(raw,p,n,escaped):
    sizes={f:4200-len(raw[f]) for f in fields}
    assert all(x>=0 for x in sizes.values())
    extra=n
    val=p.copy()
    original=raw.copy()
    for f in fields:
        qty=min(n,(1+escaped)*sizes[f])
        q=qty//2 if escaped else 0
        assert p[f].startswith(raw[f])
        original[f]=raw[f]+'"'*q+'ю'*(qty-2*q)
        val[f]=original[f]+p[f][len(raw[f]):]
        n-=qty
    assert not n and all(len(original[f])<=4200 for f in fields)
    assert reader['validate'](original,p['first'],p['last'])
    serial=reader['flatten'](val)
    assert len(serial)==len(reader['flatten'](p))+extra and json.loads(serial)==val
    return serial
def audit(side):
    notes=[{k:p[r['sides'][side]][k] for k in ('first','last',*fields)} for p in r['parts']]
    strings=[reader['flatten'](p) for p in notes]
    old=list(map(len,strings))
    ref=g['cut'](old)
    stats=collections.Counter()
    maxima=collections.Counter()
    for i,p in enumerate(notes):
        raw=json.loads(r['ref'][address(r['ref'],side,i+1)[-1]])['reply']
        capacity=sum(4200-len(raw[f]) for f in fields)
        a,b=ref[i//10]
        threshold=52001-sum(old[a:b])
        for escaped in (0,1):
            label='escaped' if escaped else 'ordinary'
            cap=(1+escaped)*capacity
            if cap>=threshold:stats[label+' boundary']+=1
            cuts={x-old[i] for x in g['bounds'](old,i) if 0<x-old[i]<=cap}|{1,cap}
            if threshold>1 and threshold<=cap:cuts.add(threshold-1)
            affected={}
            for extra in sorted(cuts):
                news=strings.copy()
                news[i]=add(raw,p,extra,escaped)
                groups=g['cut'](list(map(len,news)))
                assert groups==tuple((b[0][0],b[-1][0]+1) for b in fast['group_notes'](list(enumerate(news))))
                assert (groups!=ref)==(extra>=threshold)
                changed=sum(h-l>1 and (j>=len(ref) or ref[j]!=(l,h) or l<=i<h) for j,(l,h) in enumerate(groups))
                affected.setdefault(changed,extra)
                stats[label+' constructions']+=1
            most=max(affected)
            if most>1:stats[label+' multiple']+=1
            maxima[label]=max(maxima[label],most)
            if i+1 in (151,191,196,317,378):
                print(side,i+1,label,'chars left',capacity,'threshold',threshold,'max changed',most,'first at',affected[most])
    print(side,dict(stats),'largest changed count',dict(maxima))
if __name__=='__main__':
    for s in 'AB':audit(s)
    print('Existing input lengths, existing links, append only. No model output or speed measurements.')

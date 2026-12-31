"""What would a change to the ordering of existing board links do to the exact zoom request?"""
import runpy,sys,io,contextlib,json,collections
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    x=runpy.run_path(str(Path(__file__).with_name('exact_window.py')))
e,template,rows,stamp=(x[k] for k in ('e','template','rows','stamp'))
from affected import KEY,encode,digest
from timing20 import load
reader=load(Path(sys.argv[5]).read_bytes(),False)
def prompt(i,s,previous):
    p=e['parts'][i]['Codex']
    a,b=p['first'],p['last']
    l,h=e['spans'][i]
    shots=[[k,stamp(t)] for k,t in p['shown'] if k in previous['detail']]
    data=dict(lines=[rows[n] for n in p['lines']],context=[rows[n] for n in range(l,h+1) if n not in p['lines']],shots=shots,previous=previous)
    fmt=dict(template['fmt'],first=a,last=b,links=[],anchors=[shots[0][0]])
    instruction=template['bounds'].format(lo=a,hi=b)+template['guide']+template['zoom']+template['links']
    return (s+KEY).encode()+b'\n'.join((instruction.encode(),encode(fmt),encode(data)))
def final(p,z):
    return sorted({(n,k) for n,k in p['links'] if k not in p['detail']}|{tuple(pair) for pair in z['links']})
for s in 'AB':
    count=collections.Counter()
    affected=[]
    for i,(lo,hi) in enumerate(e['spans']):
        obj=json.loads(e['ref'][s,f'part-{i}'])
        p=obj['reply']
        pairs=p['links']
        assert reader['evidence'](pairs,dict(lines=[[n] for n in range(lo,hi+1)],context=[]),obj['images'])==pairs
        assert p['anchors']==sorted(set(p['anchors'])) and p['detail']==sorted(set(p['detail']))
        if pairs!=sorted(pairs):count['unsorted boards']+=1
        if not p['detail']:
            count['no zoom']+=1
            continue
        count['zoom']+=1
        z=json.loads(e['ref'][s,f'zoom-{i}'])
        original=prompt(i,s,p)
        assert digest(original)==z['input']
        for mode,alternative in [('sort',sorted(pairs)),('reverse',pairs[::-1])]:
            variant=dict(p,links=alternative)
            changed=prompt(i,s,variant)
            assert (original!=changed)==(pairs!=alternative)==(digest(changed)!=z['input'])
            assert len(original)==len(changed) and final(p,z['reply'])==final(variant,z['reply'])
            count[mode+' changes']+=int(original!=changed)
            if mode=='sort' and original!=changed:affected.append(i+1)
        if len(pairs)>=2 and len(set(k for n,k in pairs))>1 and len(set(n for n,k in pairs))>1:
            # Breaking the pairs can preserve both marginal lists, hence preserve counts and anchors.
            bad=next(((a,b) for a,(n,f) in enumerate(pairs) for b,(m,k) in enumerate(pairs) if n!=m and k!=f and [n,k] not in pairs and [m,f] not in pairs),None)
            if bad:
                a,b=bad
                alt=[v.copy() for v in pairs]
                alt[a][1],alt[b][1]=alt[b][1],alt[a][1]
                assert sorted(alt)!=sorted(pairs) and all(sorted(r[j] for r in alt)==sorted(r[j] for r in pairs) for j in (0,1))
                assert reader['evidence'](alt,dict(lines=[[n] for n in range(lo,hi+1)],context=[]),obj['images'])==alt
                assert prompt(i,s,dict(p,links=alt))!=original
                count['same marginal lists different mapping']+=1
                count['different final given same zoom']+=int(final(p,z['reply'])!=final(dict(p,links=alt),z['reply']))
    print(s,dict(count))
    print('sorting changes zoom at parts',affected)
    print('from 221 to 378',sum(i>220 for i in affected))
print('Existing zoom output held fixed only to isolate final assembly. Actual response to a changed input is unknown.')
# Last attempt, B only. Context for the affected labels, not a speedup estimate.
def old_intervals(affected):
    args=sys.argv
    try:
        sys.argv=[args[0],args[4]]
        with contextlib.redirect_stdout(io.StringIO()):
            stored=runpy.run_path(str(Path(__file__).with_name('bottleneck.py')))
    finally:sys.argv=args
    relevant=[stored['dur']['zoom-'+str(i-1)] for i in affected if i>220]
    print('B tail only, preceding write intervals count, sum seconds',len(relevant),round(sum(relevant),4))
assert s=='B'
old_intervals(affected)

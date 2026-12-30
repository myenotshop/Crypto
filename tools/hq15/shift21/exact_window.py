"""Relate historical cutoff tests to exact sent lines, context and previous reply."""
from pathlib import Path
import sys,io,contextlib,runpy,json,collections
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from affected import KEY,source,digest,encode
with contextlib.redirect_stdout(io.StringIO()):
    test=runpy.run_path(str(base/'cutoff.py'))
e=test['e']
c=e['c']
raw=e['srt'].read_text().strip().split('\n\n')
rows={n:[n,*part.split('\n',2)[1:]] for n,part in enumerate(raw,1)}
assert all(rows[n][2]==r[3] for n,r in c.items())
template=source(base.parents[1]/'hq14/template.json','cc5a648baf21ae2c06bfaa3260844262cc0372637469bb39a8b81a646c544f49')
def stamp(ms):return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
def checked(i,window):
    p=e['parts'][i]['Codex']
    a,b=p['first'],p['last']
    shots=[[k,stamp(t)] for k,t in p['shown']]
    core=p['lines']
    context=[rows[n] for n in window if n not in core]
    assert list(window)==sorted(set(window)) and set(core)<=set(window)
    qty=0
    for s in 'AB':
        prev=None
        for key in e['address'](e['ref'],s,i+1):
            original=json.loads(e['ref'][key])
            picks=[r for r in shots if not prev or r[0] in prev['detail']]
            data=dict(lines=[rows[n] for n in core],context=context,shots=picks)
            fmt=dict(template['fmt'],first=a,last=b,links=[],anchors=[picks[0][0]])
            if prev:data.update(previous=prev)
            else:fmt.update(detail=[])
            instruction=template['bounds'].format(lo=a,hi=b)+template['guide']+template['zoom' if prev else 'board']+template['links']
            request=b'\n'.join((instruction.encode(),encode(fmt),encode(data)))
            if digest((s+KEY).encode()+request)!=original['input']:raise ValueError('window mismatch')
            assert original['output']==digest(encode(original['reply']))
            qty+=1
            prev=original['reply']
    return qty
counts=collections.defaultdict(collections.Counter)
verified=bad=matching=0
ends={t for n,a,b,w in c.values() for t in (a,b)}
edges=[]
for i,(a,b) in enumerate(e['spans']):
    window=range(a,b+1)
    verified+=checked(i,window)
    p=e['parts'][i]['Codex']
    core=p['lines']
    photos=dict(p['shown'])
    last=max(photos.values())
    edges.extend(k for k,t in p['shown'] if t in ends)
    matching+=int(p['last']==p['shown'][-1][0])
    for alt in (window[:-1],window[1:],core):
        if list(alt)==list(window):continue
        if not set(core)<=set(alt):continue
        try:checked(i,alt)
        except ValueError:bad+=1
        else:raise AssertionError(i)
    cuts={'last pick':last}
    if core:cuts['core end']=c[core[-1]][2]
    if i+1<len(e['parts']):
        q=e['parts'][i+1]['Codex']
        cuts['next pick']=q['shown'][0][1]
        if q['lines']:cuts['next cue']=c[q['lines'][0]][1]
    for name,t in cuts.items():
        counts[name]['defined']+=1
        counts[name]['full']+=test['admissible'](window,photos,t)
        counts[name]['all cues']+=int(c[b][2]<=t)
        if core:counts[name]['core ended']+=int(c[core[-1]][2]<=t)
        else:counts[name]['no core']+=1
        counts[name]['images complete']+=int(last<=t)
    for t in [True,False,0.0,-1,None,str(last)]:
        try:test['admissible'](window,photos,t)
        except ValueError:continue
        raise AssertionError('invalid time')
    if i==308:
        _,start,end,_=c[1798]
        inside=[t for t in photos.values() if start<=t<end]
        print('309 cue 1798',start,end,'selected inside [start,end)',len(inside),'last inside',max(inside),
              'next',min(t for t in photos.values() if t>=end),'first timestamp of next part',cuts['next pick'])
        for side,who in zip('AB',('Codex','Claude Code')):
            pairs,_=e['projection'](i,side,who)
            print(side,'cue 1798 links inside/after',sum(start<=photos[k]<end for n,k in pairs if n==1798),sum(photos[k]>=end for n,k in pairs if n==1798))
assert verified==1507
print('exact inputs',verified,'changed windows rejected at first mismatch',bad,'invalid time values blocked',6*378)
print('end equals final pick',matching,'selected images on cue boundary',len(edges))
for name,d in counts.items():print(name,dict(d))
print('Assigned cue times only. No speech activity detection or causal inference.')

"""Reconcile final v2 with both stages. Distinguish context order from clock order."""
import sys,json,hashlib,io,csv,runpy,contextlib
from collections import Counter
from pathlib import Path
if not __debug__:raise RuntimeError()
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from bundle import pin,address
from affected import source,parse
with contextlib.redirect_stdout(io.StringIO()):e=runpy.run_path(str(base/'spans.py'))
srt,manifest,folder,archive=map(Path,sys.argv[1:5])
ref=pin(archive)
spans=e['spans']
c=e['c']
parts=[q for h in e['meta']['chunks'] for q in source(folder/(h+'.json'),h)]
raw=(base.parents[1]/'hq14/matrix.csv').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='1d57a799776b10e37b4c45ff9ae274abb7e4b8998f8bbc57d4b5f307765b8d1e'
episodes=[tuple(map(int,r['Реплики'].split('–'))) for r in csv.DictReader(io.StringIO(raw.decode()))]
assert len(episodes)==137 and [i for a,b in episodes for i in range(a,b+1)]==list(c)
coverage={j:[k for k,(a,b) in enumerate(spans) if a<=x<=y<=b] for j,(x,y) in enumerate(episodes,1)}
print('IDs missing one complete window',[j for j,v in coverage.items() if not v])
print('context starts after nonterminal punctuation',sum(a>1 and not c[a-1][-1].rstrip().endswith(('.','!','?')) for a,b in spans),'of',sum(a>1 for a,b in spans))
freq=Counter(x[-1] for x in c.values())
print('identical text groups',sum(v>1 for v in freq.values()),'cues',sum(v for v in freq.values() if v>1),'yes/no',freq['Так.'],freq['Ні.'])
def projection(i,s,who):
    p=parts[i][who]
    view=[json.loads(ref[k]) for k in address(ref,s,i+1)]
    board=view[0]['reply']
    last=view[-1]['reply']
    photos=dict(p['shown'])
    assert view[0]['images']==list(photos)
    for r in view:
        assert (r['reply']['first'],r['reply']['last'])==(p['first'],p['last'])
        assert set(r['reply']['anchors'])<=set(r['images'])
    zoom=board['detail']
    if zoom:assert view[-1]['images']==[k for k in photos if k in zoom]
    pairs=sorted({(n,k) for n,k in board['links'] if k not in zoom}|set(map(tuple,last['links'])))
    observed=last['observations']
    gaps=last['gaps']
    if pairs:observed+='\nСвязи SRT → кадр (гипотезы): '+', '.join(f'{n}→{k}' for n,k in pairs)
    else:gaps+='\nНет проверяемой связи SRT с кадром в этой части.'
    assert p['rules']==last['rules'] and p['observations']==observed and p['gaps']==gaps
    assert p['anchors']==sorted(set(board['anchors'])|set(last['anchors'])) and p['zoom']==zoom
    return pairs,photos
sets=[]
for s,who in zip('AB',('Codex','Claude Code')):
    count=Counter()
    groups=Counter()
    future=set()
    pos=1
    for i,pair in enumerate(parts):
        p=pair[who]
        pairs,photos=projection(i,s,who)
        ids=p['lines']
        assert ids==list(range(pos,pos+len(ids)))
        end=pos+len(ids)
        local=set()
        if not ids:groups['empty']+=1
        if not pairs:groups['no links']+=1
        for n,k in pairs:
            assert spans[i][0]<=n<=spans[i][1] and k in photos
            if n<pos:relation='before core'
            elif n>=end:
                relation='after core'
                future.add((i,n,k))
            else:relation='core'
            for tag in (relation,'cue starts after frame' if c[n][1]>photos[k] else 'cue complete by frame' if c[n][2]<=photos[k] else 'during cue'):
                count[tag]+=1
                local.add(tag)
            if c[n][1]>max(photos.values()):
                count['starts past last sample']+=1
                local.add('starts past last sample')
        groups.update(local)
        pos=end
    assert pos==2325
    sets.append(future)
    print(s,'pairs',sum(count[x] for x in ('core','before core','after core')),dict(sorted(count.items())))
    print(s,'parts by flag (nonexclusive)',dict(sorted(groups.items())))
a,b=sets
print('after-core identical triples',len(a&b),'A only',len(a-b),'B only',len(b-a))
print('All parts reconciled. Archive describes retrospective hypotheses, not verified frame meanings or live inputs.')
print('start at cue 1 (1-based parts)',[i+1 for i,(a,b) in enumerate(spans) if a==1])
print('no core cues (1-based parts)',[i+1 for i,r in enumerate(parts) if not r['Codex']['lines']])
for x in ['Так.','Ні.']:print(x,[n for n,r in c.items() if r[-1]==x])
for i in [2,4,18,23,28,83,105,131]:
    x,y=episodes[i-1]
    single=min((max(0,a-x)+max(0,y-b),k+1,(a,b)) for k,(a,b) in enumerate(spans) if a<=y and b>=x)
    a,b=single[-1]
    if a>x:missing=[(x,a-1)]
    else:missing=[]
    if b<y:missing.append((b+1,y))
    print('ID',i,(x,y),'fewest missing',single,'supplement',missing)

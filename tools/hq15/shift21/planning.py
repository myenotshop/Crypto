"""Check which assumptions make a fixed historical layout safe to ANALYSE, not to serve."""
from pathlib import Path
import ast,bisect,json,sys,copy,hashlib
if not __debug__:raise RuntimeError()
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'shift20'))
from context20b import parse
sys.path.insert(0,str(Path(__file__).resolve().parent))
from affected import source
seq=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(seq).hexdigest()=='a8e59c35d0491b53825adc7304bed5da657275f05e54a5080d2644b9b981f028'
tree=ast.parse(seq)
scope=dict(CONTEXT_MS=30000,json=json,bisect=bisect,IntakeError=ValueError)
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('bridge','plan')],type_ignores=[]),'<sequence>','exec'),scope)
plan=scope['plan']
def cue(n,a,b,w):
    def stamp(t):return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}'
    return dict(number=n,text=w,stamp=stamp(a)+' --> '+stamp(b),start_ms=a,end_ms=b)
def layout(blocks):
    return [(b['first'],b['last'],tuple(q['number'] for q in b['lines']),tuple(q[0] for q in b['context'])) for b in blocks]
synthetic=dict(count=150,picks=[dict(i=i,t=i,change=0) for i in range(150)],cues=[cue(i+1,i*1000,i*1000+950,'test') for i in range(150)])
baseline=layout(plan(None,synthetic))
for new in ['x','test.','test '+'X'*32000]:
    modified=copy.deepcopy(synthetic)
    modified['cues'][39]['text']=new
    try:result=layout(plan(None,modified))
    except ValueError as err:
        assert len(new)>30000 and "Контекст не обрезан" in str(err)
        print("large edit blocked by context guard")
        continue
    print('synthetic',len(new),'chars, end punctuation',new.endswith('.'),'first split',baseline[0][1],result[0][1])
    assert (result==baseline)==(new=='x')
srt=Path(sys.argv[2])
c=parse(srt.read_bytes())
rows=[cue(*r) for r in c.values()]
meta=source(Path(sys.argv[3]),'48e6dc4c6ed71cb03f852f5951fb96c66efc6f9f60dc8e825c922f29f54d41aa')
blocks=[q['Codex'] for h in meta['chunks'] for q in source(Path(sys.argv[4])/(h+'.json'),h)]
assert len(blocks)==378
picks=[dict(i=i,t=ms/1000,change=0) for b in blocks for i,ms in b['shown']]
assert len(picks)==16673 and all(x['i']<y['i'] for x,y in zip(picks,picks[1:]))
owners={n:i for i,b in enumerate(blocks) for n in b['lines']}
def size(q):return len(json.dumps(q,ensure_ascii=False))
def stats(rows):
    sums=[sum(size(rows[n-1]) for n in b['lines']) for b in blocks]
    starts=[q['start_ms'] for q in rows]
    pos=0
    context=[]
    for b in blocks:
        k=len(b['lines'])
        context.append(size(scope['bridge'](rows,starts,pos,k,b['shown'][0][1],b['shown'][-1][1])))
        pos+=k
    # A tentative 48-shot window may extend beyond a chosen split.
    # Bound its weight by all archived blocks intersecting those 48 images.
    origin=[i for i,b in enumerate(blocks) for _ in b['shown']]
    worst=max(sum(sums[origin[i]:origin[min(i+47,len(origin)-1)]+1]) for i in range(len(origin)))
    return max(sums),worst,max(context)
print('recorded core, bound for tentative 48, context (chars)',stats(rows))
base=[(b['first'],b['last'],tuple(b['lines'])) for b in blocks]
def trial(rows,flag):
    s=dict(mode='study',count=411614,picks=[dict(x,change=flag) for x in picks],cues=rows)
    return layout(plan(None,s))
events=(402,403,1453,1691,1697,1777,1782,1934,1943)
for flag in [0,3]:
    before=trial(rows,flag)
    print('artificial change score',flag,'parts',len(before),'original layout',base==[r[:3] for r in before])
    for preserve in (True,False):
        modified=copy.deepcopy(rows)
        for i in events:
            word=modified[i-1]['text']
            modified[i-1]['text']=('[fixture] '+word if preserve else word+' [fixture]')
        after=trial(modified,flag)
        flips=[i for i in events if rows[i-1]['text'].rstrip().endswith(('.','?','!'))!=modified[i-1]['text'].rstrip().endswith(('.','?','!'))]
        print('flipped punctuation flags',flips,'same layout',before==after,'bounds',stats(modified))
        if preserve:assert before==after
print('Conditional only. No historical change scores or unrounded timestamps reconstructed. No production replan.')
# Inspect every possible start of the following cue within half a millisecond of each rounded shot.
times=[t for b in blocks for _,t in b['shown']]
begins=[]
total=0
for b in blocks:
    begins.append(total)
    total+=len(b['shown'])
for i in [403,1782,1934]:
    t=c[i+1][1]
    lo=max(0,bisect.bisect_right(times,t-.501)-1)
    hi=bisect.bisect_right(times,t+.501)-1
    gap=t-c[i][2]
    targets=[(j,k-b) for j,b in enumerate(begins) for k in range(lo,hi+1) if 36<=k-b<48]
    print('suffix effect',i,'gap ms',gap,'positions',targets,'eligible',bool(targets and gap<900))
index=329
start=begins[index]
print('archived size of 329',len(blocks[index]['shown']))
for j in range(36,48):
    slot=start+j
    ids=[n for n,(_,a,_,_) in c.items() if times[slot]<=a<times[slot+1]]
    if ids:
        n=ids[0]
        print('offset',j,'next cue',n,'gap',c[n][1]-c[n-1][2],'end mark',c[n-1][3].rstrip()[-1])
# Two local witnesses with the same first archived boundary. Only the jump score differs.
local=[dict(x,i=k) for k,x in enumerate(picks[start:start+96])]
localrows=[dict(r,number=i) for i,r in enumerate([r for r in rows if times[start]<=r['start_ms']<times[start+95]],1)]
for change in [0,3]:
    local[44]['change']=change
    seq=[]
    for edit in ['none','suffix','prefix']:
        projected=copy.deepcopy(localrows)
        target=next(r for r in projected if r['start_ms']==c[1934][1])
        if edit=='suffix':target['text']+=' [fixture]'
        if edit=='prefix':target['text']='[fixture] '+target['text']
        seq.append(len(plan(None,dict(count=96,picks=local,cues=projected))[0]['shots']))
    assert seq==[44,48 if not change else 44,44]
    print('local witness at 329, jump score',change,'original/suffix/prefix lengths',seq)

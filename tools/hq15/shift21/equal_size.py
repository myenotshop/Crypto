"""Flip one direction word per old rules field in detached copies. Simulate variable, source-sensitive summaries."""
import runpy,io,contextlib,random,collections,json,re,sys
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    r=runpy.run_path(str(Path(__file__).with_name('revisions_zoom.py')))
from timing20 import encode,digest,load
code=Path(sys.argv[5]).read_bytes()
reader=load(code,False)
fast=load(code,False)
fast['flatten']=lambda row:row[1]
def row(v):return (v,reader['flatten'](v))
def reply(start,end,amount,key):
    d=dict(first=start,last=end,rules=key,observations='x',gaps='y')
    remaining=amount-len(reader['flatten'](d))
    for f in ['observations','gaps','rules']:
        add=min(remaining,4200-len(d[f]))
        d[f]+='а'*add
        remaining-=add
    assert not remaining and len(reader['flatten'](d))==amount
    assert reader['validate'](d,start,end)==d
    return row(d)
def evaluate(s,notes,lengths,base,full=False,stable=None):
    cache={}
    misses=[]
    shape=[]
    depth=0
    while len(notes)>1:
        groups=list(fast['group_notes'](notes))
        if full:assert [[d for d,_ in batch] for batch in groups]==list(reader['group_notes']([d for d,t in notes]))
        shape.append(tuple(map(len,groups)))
        output=[]
        assert len(groups)<len(notes)
        for j,batch in enumerate(groups):
            if len(batch)==1:
                output.append(batch[0])
                continue
            label=(depth,j)
            lo=batch[0][0]['first']
            hi=batch[-1][0]['last']
            children=tuple(t for d,t in batch)
            exact=(s,label,lo,hi,children)
            if label in base and base[label][0]==exact:
                value=base[label][1]
            else:
                misses.append(label)
                # Controlled exception: a level can return the same output despite changed input.
                if depth==stable:value=base[label][1]
                else:
                    payload='['+','.join(children)+']'
                    if full:assert payload==reader['flatten']([d for d,t in batch])
                    key=digest(encode([s,label,lo,hi])+payload.encode())
                    value=reply(lo,hi,lengths[depth][j],key)
            cache[label]=exact,value
            output.append(value)
        notes=output
        depth+=1
    return cache,misses,shape,notes[0][1]
def flips(s):
    old=[row({k:p[r['sides'][s]][k] for k in ('first','last','rules','observations','gaps')}) for p in r['parts']]
    rev={'ниже':'выше','выше':'ниже'}
    counts=collections.Counter()
    examples=[]
    for seed in (31,44,79,82,92):
        rng=random.Random(seed)
        lengths=[[rng.randrange(4100,10601) for j in range(40)] for _ in range(6)]
        if seed==82:
            # Three batches of ten, seven, and an unmerged singleton.
            lengths[0][:38]=[4750+i for i in range(30)]+[7200+i for i in range(8)]
        if seed==92:
            lengths[0][:38]=[11800+i for i in range(38)]
            lengths[1][:10]=[11000+i for i in range(10)]
        saved,initial,tree,root=evaluate(s,old,lengths,{},True)
        assert len(initial)==len(saved)
        if seed==82:assert tree[1][-1]==1
        if seed==92:assert len(tree)==4
        assert not evaluate(s,old,lengths,saved)[1]
        print(s,seed,'groups at level two',tree[1],'tree depth',len(tree))
        for i,(item,raw) in enumerate(old):
            match=re.search(r'\b(ниже|выше)\b',item['rules'])
            if not match:continue
            start,end=match.span()
            new=old.copy()
            new[i]=row(dict(item,rules=item['rules'][:start]+rev[match.group()]+item['rules'][end:]))
            assert new[i][1]!=raw and len(new[i][1])==len(raw) and len(new[i][1].encode())==len(raw.encode())
            full=i+1 in (235,317,348)
            issued,calls,shape,answer=evaluate(s,new,lengths,saved,full)
            assert set(issued)==set(saved) and tree==shape and root!=answer
            j=i
            expected=[]
            for level,groups in enumerate(tree):
                for pos,n in enumerate(groups):
                    if j<n:break
                    j-=n
                if n>1:expected.append((level,pos))
                j=pos
            assert expected==calls
            counts[len(calls)]+=1
            if full:
                same,second,_,top=evaluate(s,new,lengths,saved,True,stable=0)
                assert second==calls[:1] and top==root and same[second[0]][0]!=saved[second[0]][0]
                assert not evaluate(s,new,lengths,issued)[1]
                if seed==31:examples.append((i+1,match.group(),calls))
    print(s,'positions',sum(counts.values())//5,'changed merge counts over five trees',dict(counts))
    print('example paths',examples)
for s in 'AB':flips(s)
print('Only exact grouping inputs are tested, no claims about delivery, model behaviour or semantic validity.')

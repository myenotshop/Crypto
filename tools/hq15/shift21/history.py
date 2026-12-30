"""Retain withdrawn links on demand even when the final record no longer points to their part."""
import io,contextlib,runpy,json,collections,sys
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    z=runpy.run_path(str(Path(__file__).with_name('revisions_zoom.py')))
e=z['e']
ref,parts,sides,index=(e[k] for k in ('ref','parts','sides','index'))
from bundle import read,Incomplete,address
def generate():
    history={(s,n):[] for s in sides for n in e['c']}
    for s,key in sides.items():
        for i,pair in enumerate(parts,1):
            item=pair[key]
            prior=set(map(tuple,json.loads(ref[s,'part-'+str(i-1)])['reply']['links']))
            final={(n,k) for n in e['c'] for j,k in index[s,n] if j==i}
            for n,k in sorted(prior|final):
                if k not in item['zoom']:
                    assert (n,k) in prior&final
                    status='untouched'
                elif (n,k) in prior&final:status='repeated'
                elif (n,k) in final:status='added'
                else:status='withdrawn'
                history[s,n].append((i,k,status))
    return {k:tuple(v) for k,v in history.items()}
def retrieve(s,n,h):
    e['checked'](s,n)
    ids={e['owner'][n]}|{i for i,k,t in h[s,n]}
    stages=tuple(x for i in sorted(ids) for x in address(ref,s,i))
    return (s,n,e['c'][n],h[s,n],stages,tuple(ref[x] for x in stages))
history=generate()
if __name__=='__main__':
    for s,who in sides.items():
        # Independent census, from originals only, before reverse lookup.
        expected={n:[] for n in e['c']}
        needed={n:{e['owner'][n]} for n in e['c']}
        for i in range(1,379):
            stages=[json.loads(ref[key]) for key in address(ref,s,i)]
            old=z['pairs'](stages[0])
            new=z['pairs'](stages[1]) if len(stages)>1 else set()
            zoom=set(stages[1]['images']) if len(stages)>1 else set()
            for n,k in sorted(old|new):
                label=('added' if (n,k) not in old else 'repeated' if (n,k) in new
                       else 'withdrawn' if k in zoom else 'untouched')
                expected[n].append((i,k,label))
                needed[n].add(i)
        missing=[]
        counter=collections.Counter()
        errors=0
        def accept(pack,s,n):
            e['checked'](s,n)
            side,num,cue,links,stages,raw=pack
            e['checked'](side,num)
            if type(cue)!=tuple or tuple(map(type,cue))!=(int,int,int,str) or (side,num,cue)!=(s,n,e['c'][n]):raise Incomplete()
            if type(links)!=tuple or any(type(x)!=tuple or tuple(map(type,x))!=(int,int,str) for x in links):raise Incomplete()
            if links!=tuple(expected[n]):raise Incomplete()
            if stages!=tuple(x for i in sorted(needed[n]) for x in address(ref,s,i)):raise Incomplete()
            read(ref,stages,raw)
        for n in expected:
            pack=retrieve(s,n,history)
            accept(pack,s,n)
            links=pack[3]
            final=tuple((i,k) for i,k,t in links if t!='withdrawn')
            assert final==index[s,n]
            covered={e['owner'][n]}|{i for i,k in final}
            for pos,(i,k,t) in enumerate(links):
                counter[t]+=1
                if t=='withdrawn' and i not in covered:missing.append((n,i,k))
                if t!='withdrawn':continue
                for kind in ['added','repeated','untouched',None]:
                    altered=links[:pos]+(((i,k,kind),) if kind else ())+links[pos+1:]
                    bad=retrieve(s,n,{(s,n):altered})
                    try:accept(bad,s,n)
                    except Incomplete:errors+=1
                    else:raise AssertionError()
        print(s,dict(sorted(counter.items())),'withdrawal mutations rejected',errors)
        print('archived removals outside final lookup',len(missing),'cues',len({n for n,i,k in missing}),'parts',len({i for n,i,k in missing}))
        print('cue, part (1-based), frame',missing)
        assert errors==4*counter['withdrawn']
    print('Validation of retrospective addresses only. Textual and unlinked references need a separate context audit.')

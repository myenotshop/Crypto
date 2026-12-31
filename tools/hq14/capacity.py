"""Counterfactual only. No editor import or network. Use a fixed pool per side."""
import json, heapq, math
from collections import Counter
from pathlib import Path
from checkpoint import source, PEOPLE, require, HERE
from compare import KEY

def jobs(parts,who):
    # Both prompts are preserved. Zoom starts after the same reader's board.
    raw=[1+bool(p[who]['zoom']) for p in parts]
    # Exact first reduction follows 0.5.15 group_notes. Later widths are a
    # lower bound, as unarchived intermediate answers may exceed the size limit.
    notes=[{k:p[who][k] for k in ('first','last','observations','rules','gaps')} for p in parts]
    sizes=[len(json.dumps(n,ensure_ascii=False,separators=(',',':'),sort_keys=True)) for n in notes]
    groups=[]; n=size=0
    for s in sizes:
        if n and (size+s>52000 or n>=10):
            groups.append(n)
            n=size=0
        n+=1
        size+=s
    groups.append(n)
    return raw,groups

def simulate(raw,groups,width,early):
    if type(width)!=int or width not in (1,2,4,8) or any(v not in (1,2) for v in raw):
        raise ValueError('capacity')
    require(sum(groups)==len(raw) and all(1<=g<=10 for g in groups),'partition')
    # Unit of time = service time of one model call. No assumed speed from batching.
    heap=[0]*width
    def task(ready,duration):
        t=max(ready,heapq.heappop(heap))+duration
        heapq.heappush(heap,t)
        return t
    calls=sum(raw)
    if not early:
        for d in raw:task(0,d)
        barrier=max(heap)
    level=[]
    i=0
    for k in groups:
        ready=max(task(0,d) for d in raw[i:i+k]) if early else barrier
        i+=k
        level.append(task(ready,1) if k>1 else ready)
        calls+=int(k>1)
    while len(level)>1:
        out=[]
        for j in range(0,len(level),10):
            pack=level[j:j+10]
            out.append(task(max(pack) if early else max(level),1) if len(pack)>1 else pack[0])
            calls+=int(len(pack)>1)
        level=out
    return dict(calls_including_probe=calls+1,units=1+level[0])

def run(root):
    meta,parts,_,_,_=source(root)
    budget=json.loads((HERE/'review.json').read_bytes())
    attempts=budget['active_attempts']
    t=budget['target_s']
    prep=1862.729
    tail=attempts[-1]['seconds']-attempts[-1]['review']-82.062
    work=t-prep-tail
    out=dict(source=KEY,projection_only=True,full_run_proven=False,training=False,
             target_s=t,prep_s=prep,tail_s=round(tail,3),available_s=round(work,3),streams={})
    for who in PEOPLE:
        raw,groups=jobs(parts,who)
        rows=[]
        for width in [1,2,4,8]:
            old=simulate(raw,groups,width,False)
            new=simulate(raw,groups,width,True)
            require(old['calls_including_probe']==new['calls_including_probe'],'lost calls')
            rows.append(dict(width=width,barrier=old['units'],pipeline=new['units'],
                             barrier_ceiling_s=round(work/old["units"],3),pipeline_ceiling_s=round(work/new["units"],3)))
        out['streams'][who]=dict(board=len(raw),zoom=sum(raw)-len(raw),first_groups=groups,
                       lower_bound_calls=new['calls_including_probe'],widths=rows)
    out['min_calls']=sum(x['lower_bound_calls'] for x in out['streams'].values())
    out['max_avoidable_vs_observed']=budget['metrics']['calls']-out['min_calls']
    return out
if __name__=='__main__':
    import sys
    print(json.dumps(run(Path(sys.argv[1])),indent=2))

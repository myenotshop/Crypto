"""Reconcile the saved assessment against the immutable L1 candidate. No editor."""
import csv, json, sys, re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'l1_speed'))
from review import source, map_parts, PEOPLE, require, links, metrics
from compare import read, CAPTIONS

def check(root):
    meta,parts,cues,intervals,stats=source(root)
    map_parts(parts,meta,cues)
    with (HERE/'matrix.csv').open(encoding='utf8') as f:data=list(csv.DictReader(f))
    times={i:t for p in parts for i,t in p['Codex']['shown']}
    a,b=[links(parts,k,cues) for k in PEOPLE]
    media={}
    owners={n:j for j,p in enumerate(parts,1) for n in p['Codex']['lines']}
    by_frame={i:j for j,p in enumerate(parts,1) for i,t in p['Codex']['shown']}
    neighbours={}
    for j,((lo,hi,t),r) in enumerate(zip(intervals,data,strict=True),1):
        require((str(j),f'{lo}–{hi}',t)==(r['ID'],r['Реплики'],r['Время']),f'ID {j}')
        require(r['Части 1-based']==f'{owners[lo]}–{owners[hi]}','part numbering')
        missing=[]
        for n in range(lo,hi+1):
            start,end=cues[n]
            if not any(start<=t<end for i,t in parts[owners[n]-1]['Codex']['shown']):
                picks=[i for i,v in times.items() if start<=v<end]
                require(bool(picks) and all(abs(by_frame[f]-owners[n])==1 for f in picks),'outside neighbour')
                missing.append(n)
                neighbours[n]=dict(time_only=picks,codex=sorted(a[n]),claude=sorted(b[n]))
        require(missing==list(map(int,re.findall(r'\d+',r['Пограничные']))),'boundary mismatch')
        if r['Нужно']!='—':
            media[j]=dict(first=lo,last=hi,start_ms=cues[lo][0],end_ms=cues[hi][1],need=r['Нужно'])
    require(len(neighbours)==38 and len(data)==137,'coverage')
    # Recompute each intermediate audit assuming completed parts form a prefix.
    records=[]
    for f in sorted((root/'отчёты/замеры-редактора').glob('L1-*.json')):
        rec=json.loads(f.read_bytes())
        if rec['status']=='already_present':continue
        if rec.get('version')!='0.5.15-L1' or rec.get('cues')!=2324:continue
        links_by_side=[]
        for k in PEOPLE:
            sub=parts[:rec[k][0]]
            pairs=links(sub,k,cues)
            links_by_side.append({(c,i) for c,ids in pairs.items() for i in ids})
            empty=[j for j,x in enumerate(sub,1) if not any(links([x],k,cues).values())]
            require(empty==rec['audit']['no_links'][k],'empty parts')
        x,y=links_by_side
        got=dict(common=len(x&y),different=len(x^y),unlinked=len(cues)-len({n for n,i in x|y}))
        require(all(rec['audit'][k]==v for k,v in got.items()),'prefix audit')
        records.append(dict(utc=rec['started_utc'],seconds=rec['seconds'],review=round(rec['review_time'],3),
                          calls=rec['calls'],parts=[rec[k][0] for k in PEOPLE],prefix_consistent=True))
    records.sort(key=lambda r:r['utc'])
    require(len(records)==5,'unexpected attempt')
    m=metrics(root/'отчёты/замеры-редактора')
    target=m['elapsed_seconds']/20
    return dict(active_attempts=records,metrics=m,review_s=round(sum(r['review'] for r in records),3),
      target_s=round(target,3),required_factor_inside_attempts=round(m['measured_seconds']/target,4),
      measured_limit_wait_s=None,actual_concurrency=None,elapsed_speedup_proven=False,
      counts_by_reviewer=Counter(r['Итог'] for r in data),intervals=len(data),media=media,
      boundary_cues=neighbours,boundary_without_either_link=sum(not(a[n]|b[n]) for n in neighbours),
      accepted=False,training=False,model_calls_this_check=0)
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),ensure_ascii=False,indent=2))

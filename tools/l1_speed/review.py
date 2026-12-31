"""Offline L1 audit. Output is a review queue, never an approved lesson."""
import csv, json, re, sys
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hm_l1'))
from compare import source, map_parts, PEOPLE, require

CASES = [
    ('three_bodies',733,775),('pause',780,803),('correction',1411,1444),
    ('impulse',1445,1457),('body_shadow',1491,1506),
    ('confirm',1631,1647),('bos',2156,2170),
]
MARKER='Связи SRT → кадр (гипотезы): '

def metrics(folder):
    keys=['fd376b7421','9311e18f50','e04f0b781e','e097a161fc','50d9250a8e']
    times=[]
    for key in keys:
        files=list(folder.glob('L1-'+key+'*.json'))
        require(len(files)==1,'missing or duplicate measurement')
        v=json.loads(files[0].read_bytes())
        require(v['version']=='0.5.15-L1' and v['cues']==2324 and v['pictures']==16673,'different input counts')
        times.append(v)
    require([v['status'] for v in times]==['incomplete']*4+['candidate_read_back'],'wrong sequence')
    def start(v):return datetime.fromisoformat(v['started_utc'])
    gaps=[(start(b)-start(a)).total_seconds()-a['seconds'] for a,b in zip(times,times[1:])]
    require(min(gaps)>=0,'overlap')
    last=times[-1]
    return dict(measured_seconds=round(sum(v['seconds'] for v in times),3),
                between_seconds=round(sum(gaps),3),gaps_seconds=[round(x,3) for x in gaps],
                elapsed_seconds=round((start(last)-start(times[0])).total_seconds()+last['seconds'],3),
                calls=sum(v['calls'] for v in times),last_review_percent=round(last['review_time']*100/last['seconds'],3),
                last_review_seconds=round(last['review_time'],3),last_send_seconds=round(last['send_time'],3),
                seconds_for_10x_last=round(last['seconds']/10,3),
                full_fresh_replay_measured=False)

def links(parts,who,cues):
    result=defaultdict(set)
    for part in parts:
        row=part[who]
        fields=row['observations'].rsplit('\n'+MARKER,1)
        if len(fields)==1:continue
        shown=dict(row['shown'])
        for pair in fields[1].split(', '):
            require(re.fullmatch('[0-9]+→[0-9]+',pair),'link')
            c,i=map(int,pair.split('→'))
            require(c in cues and i in shown,'wrong link')
            result[c].add(i)
    return result

def classify(x,y):
    if not (x or y):return 'neither'
    if not x:return 'claude_only'
    if not y:return 'codex_only'
    if x==y:return 'same'
    return 'partial' if x & y else 'disjoint'

def review(root,out):
    meta,parts,cues,intervals,stats=source(root)
    map_parts(parts,meta,cues)
    a,b=[links(parts,w,cues) for w in PEOPLE]
    owner={c:j for j,p in enumerate(parts,1) for c in p['Codex']['lines']}
    buckets=defaultdict(int)
    common=unique=0
    rows=[]
    targeted=set()
    for j,(lo,hi,time) in enumerate(intervals,1):
        for n in range(lo,hi+1):
            common+=len(a[n]&b[n])
            unique+=len(a[n]^b[n])
            label=classify(a[n],b[n])
            buckets[label]+=1
            issues=[key for key,start,end in CASES if start<=n<=end]
            if issues:targeted.add(owner[n])
            rows.append([j,n,owner[n],label,' '.join(issues),' '.join(map(str,sorted(a[n]))),
                         ' '.join(map(str,sorted(b[n])))])
    ref=stats['audit']
    require((common,unique,buckets['neither'])==(ref['common'],ref['different'],ref['unlinked']),'audit mismatch')
    # Include neighbouring parts for independent visual review even if they contain no speech.
    selected={j for i in targeted for j in [i-1,i,i+1] if 1<=j<=len(parts)}
    selected.update(i for i,p in enumerate(parts,1) if not p['Codex']['lines'])
    group=[parts[i-1] for i in sorted(selected)]
    def requests(chunk):
        return sum(1+bool(p[w]['zoom']) for p in chunk for w in PEOPLE)
    result=dict(metrics=metrics(root/'отчёты/замеры-редактора'),cues=dict(buckets),
                common_pairs=common,one_sided_pairs=unique,parts=sorted(selected),
                board_zoom_all=requests(parts),board_zoom_focus=requests(group),
                scope='review priorities only',ready_for_training=False,model_calls=0)
    out.mkdir(parents=True,exist_ok=True)
    with (out/'links.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['interval','cue','part_1based','frame_overlap','review','codex','claude'])
        w.writerows(rows)
    (out/'results.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='ascii')
    return result

if __name__=='__main__':
    print(review(*map(Path,sys.argv[1:])))

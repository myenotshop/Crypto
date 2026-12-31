"""Cold L1, fixed work and barriers of 0.5.15. Offline, no editor or client."""
import json, sys, math, zipfile
from statistics import median
from archive_audit import HERE, PEOPLE, measure, pool, require

def stage_bound(resources, width):
    if type(width)!=int or width<1 or not resources or any(type(x) not in (int,float)
                or not math.isfinite(x) or x<=0 for x in resources):raise ValueError("stage")
    return max(max(resources),sum(resources)/width)

def reads(path,review):
    # Millisecond proxy resolution matches cache_result. Separate attempts before differencing.
    windows={}
    for f in (HERE.parents[1]/'отчёты/замеры-редактора').glob('L1-*.json'):
        d=json.loads(f.read_bytes())
        if d['started_utc'] in {x['utc'] for x in review['active_attempts']}:
            from datetime import datetime
            windows[datetime.fromisoformat(d['started_utc']).timestamp()]=d
    require(len(windows)==5,'logs')
    with zipfile.ZipFile(path) as z:
        meta=json.loads(z.read('index.json'))
        for code,who in zip('AB',PEOPLE,strict=True):
            seq=sorted([(d['mtime_ns']/1e9,d['label']) for d in json.loads(z.read('notes/'+code+'.json'))]+
                       [(ns/1e9,k) for k,ns in meta['summary_times_ns'][code].items()])
            dur={}
            for start,d in windows.items():
                begin=start+dict(d['stages'])['Разбор урока']
                group=[(t,k) for t,k in seq if begin-1<=t<=start+d[who][2]+1]
                for (t0,_),(t1,k) in zip(group,group[1:]):dur[k]=t1-t0
            typical={t:round(median(v for k,v in dur.items() if k.startswith(t+'-')),3)
                     for t in ['part','zoom','roll']}
            for _,k in seq:dur.setdefault(k,typical[k.split('-')[0]])
            stages=[[dur[f'part-{i}']+dur.get(f'zoom-{i}',0) for i in range(378)]]
            stages.extend([[dur[f'roll-{j}-{i}'] for i in range(n)] for j,n in enumerate((38,5,1))])
            require(len(dur)==sum(map(len,stages))+sum(k.startswith('zoom-') for k in dur),'extra')
            yield who,stages

def budget(target,seconds,prep,tail,overhead,wait):
    require(seconds>0 and min(prep,tail,overhead,wait)>=0 and target>0,'budget')
    remaining=target-tail-wait
    charged=seconds*(1+overhead)
    return dict(overhead_pct=round(overhead*100),wait_s=wait,
                max_prep_s=round(remaining-charged,3),
                spare_s=round(remaining-charged-prep,3),
                required_speed_factor=round(charged/(remaining-prep),4) if remaining>prep else None)

def assess(path):
    ref=json.loads(json.dumps(measure(path)))
    require(ref==json.loads((HERE/'cache_result.json').read_bytes()),'archive')
    times=json.loads((HERE/'capacity.json').read_bytes())
    project=json.loads((HERE/'review.json').read_bytes())
    prep,tail,target=[times[k] for k in ('prep_s','tail_s','target_s')]
    stages=dict(reads(path,project))
    out=dict(projection=True,launched=False,achieved=False,quota_observed=False,
        target_s=target,prep_s=prep,tail_s=tail,policies=[])
    for width in (4,6,8):
        per={}
        for who,groups in stages.items():
            lb=[stage_bound(g,width) for g in groups]
            fifo=sum(pool(g,width) for g in groups)
            require(round(fifo,3)==ref['readers'][who]['proxy_review_s'][str(width)],'replay')
            serial=sum(sum(g) for g in groups)
            per[who]=dict(plain_division_s=round(serial/width,3),
                          final_only_bound_s=round((serial-groups[-1][0])/width+groups[-1][0],3),
                          stages_s=[round(x,3) for x in lb],lower_s=round(sum(lb),3),
                          fifo_s=round(fifo,3))
        floor=max(x['lower_s'] for x in per.values())
        fifo=max(x['fifo_s'] for x in per.values())
        out['policies'].append(dict(width=width,cpu_needed=width*2,free_gib_needed=2+1.5*width,
             readers=per,optimistic_min_s=round(prep+floor+tail,3),
             rescheduling_saving_ceiling_s=round(fifo-floor,3),
             scenarios=[budget(target,fifo,prep,tail,extra,wait)
                 for extra in (0,.10,.25) for wait in (0,600)]))
    return out

if __name__=='__main__':print(json.dumps(assess(sys.argv[1]),indent=2))

"""Project both readers independently under a serial-history hypothesis."""
from capacity import run, HERE, PEOPLE, require
import json

def estimate(root):
    schedule=run(root)
    data=json.loads((HERE/'review.json').read_bytes())
    attempts={x['utc']:x for x in data['active_attempts']}
    measured={k:[] for k in PEOPLE}
    for f in sorted((root/'отчёты/замеры-редактора').glob('L1-*.json')):
        obj=json.loads(f.read_bytes())
        if obj['started_utc'] not in attempts:continue
        ((_,start),)=[v for v in obj['stages'] if v[0]=='Разбор урока']
        for k in PEOPLE:
            dt=obj[k][2]-start
            require(0<dt<obj['review_time']+1,'timing')
            measured[k].append(dt)
    result={'measured_concurrency':None,'forecast_only':True,'scenarios':[]}
    for prep in (schedule['prep_s'],900,0):
        # 0 is a theoretical bound, not an assumption of free preprocessing.
        allowed=schedule['target_s']-prep-schedule['tail_s']
        for width in (4,8):
            total=0
            row={'prep_s':prep,'width_per_side':width,'available_s':round(allowed,3),'readers':{}}
            for k in PEOPLE:
                require(len(measured[k])==5,'attempts')
                rec=schedule['streams'][k]
                units=next(r['barrier'] for r in rec['widths'] if r['width']==width)
                cost=sum(measured[k])/rec['lower_bound_calls']
                total=max(total,units*cost)
                row['readers'][k]=dict(elapsed_across_attempts_s=round(sum(measured[k]),3),
                    serial_proxy_s=round(cost,3),ceiling_s=round(allowed/units,3),
                    reduction_pct=round(max(0,1-allowed/(units*cost))*100,2),
                    calls_per_hour_if_uniform=round(rec['lower_bound_calls']*3600/allowed,2))
            wall=prep+total+schedule['tail_s']
            row.update(projected_s=round(wall,2),projected_factor=round(data['metrics']['elapsed_seconds']/wall,2))
            result['scenarios'].append(row)
    return result
if __name__=='__main__':print(json.dumps(estimate(HERE.parents[1]),indent=2))

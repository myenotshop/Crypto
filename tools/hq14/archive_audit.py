"""Reconstruct cache chronology; no raw image, audio or reply leaves the zip."""
import json,sys,heapq,statistics,re
from datetime import datetime
from pathlib import Path
from zipfile import ZipFile
from checkpoint import HERE,PEOPLE,require
from compare_notes import audit

def pool(jobs,width):
    lanes=[0.]*width
    for elapsed in jobs:
        heapq.heapreplace(lanes,lanes[0]+elapsed)
    return max(lanes)

def measure(path):
    verified=audit(path)
    review=json.loads((HERE/'review.json').read_bytes())
    attempts=review['active_attempts']
    records={j['utc']:j for j in attempts}
    for f in (HERE.parents[1]/'отчёты/замеры-редактора').glob('L1-*.json'):
        r=json.loads(f.read_bytes())
        if r['started_utc'] in records:records[r['started_utc']]=r
    times=[(datetime.fromisoformat(utc).timestamp(),r) for utc,r in records.items()]
    report=dict(training=False,model_calls=0,concurrency_verified=False,quota_wait_s=None,
                saved_by_run=[0]*5,readers={},forecasts=[])
    with ZipFile(path) as z:
        m=json.loads(z.read('index.json'))
        report.update(png_entries=m['receipt_png'],unique_png_receipts=m['receipt_unique'],
                      frames=len(m['selected_ms']),audio=len(m.get('audio_s',{})))
        totals={}
        for side,who in zip('AB',PEOPLE):
            require(verified[side] and verified[side]['all_cache_rows_match'],'incomplete notes')
            files=json.loads(z.read('notes/'+side+'.json'))
            events=sorted((v/1e9,k) for k,v in [(x['label'],x['mtime_ns']) for x in files]+list(m['summary_times_ns'][side].items()))
            order=[k for t,k in events]
            expected=[f'{kind}-{i}' for i in range(378) for kind in ('part','zoom') if kind=='part' or f'zoom-{i}' in order]
            for j,n in enumerate((38,5,1)):expected.extend(f'roll-{j}-{i}' for i in range(n))
            require(order==expected,'not serial compatible')
            gaps={};runs=[]
            for j,(start,rec) in enumerate(times):
                t0=next(s for k,s in rec['stages'] if k=='Разбор урока')
                # ISO stamps in logs have whole-second resolution.
                subset=[(t,k) for t,k in events if start+t0-1<=t<=start+rec[who][2]+1]
                report['saved_by_run'][j]+=len(subset)
                runs.append(dict(count=len(subset),last=subset[-1][1] if subset else None,
                            tail_approx_s=round(max(0,start+rec[who][2]-subset[-1][0]),1) if subset else None))
                for (a,_),(b,k) in zip(subset,subset[1:]):gaps[k]=b-a
            require(sum(x['count'] for x in runs)==len(events),'bad time assignment')
            stats={}
            for category in ['part','zoom','roll']:
                vals=[v for k,v in gaps.items() if k.startswith(category+'-')]
                stats[category]=dict(n=len(vals),median_s=round(statistics.median(vals),3),
                   mean_s=round(statistics.mean(vals),3),elapsed_s=round(sum(vals),3),max_s=round(max(vals),3))
            # For the first write of each run, no preceding write is in the same run.
            # Use a within-stage median as a proxy, not a measured request time.
            duration={k:gaps.get(k,stats[k.split('-')[0]]['median_s']) for k in order}
            totals[who]={}
            for w in [1,2,4,6,8]:
                raw=pool([duration[f'part-{i}']+duration.get(f'zoom-{i}',0) for i in range(378)],w)
                merges=sum(pool([duration[k] for k in order if k.startswith(f'roll-{level}-')],w) for level in range(3))
                totals[who][w]=round(raw+merges,3)
            report['readers'][who]=dict(serial_compatible=True,saved=len(order),runs=runs,inter_write=stats,
                     estimated_first_writes=len(order)-len(gaps),text=verified[side]['counts'],proxy_review_s=totals[who])
    report['unmatched_counter']=[r['calls']-n for r,n in zip(attempts,report['saved_by_run'],strict=True)]
    for prep in (1862.729,900):
        for w in (1,2,4,6,8):
            duration=max(totals[k][w] for k in PEOPLE)
            seconds=prep+65.384+duration
            report['forecasts'].append(dict(prep_s=prep,lanes_per_reader=w,proxy_wall_s=round(seconds,1),
                  proxy_factor=round(review['metrics']['elapsed_seconds']/seconds,2),
                  headroom_s=round(review['target_s']-seconds,1)))
    return report
if __name__=='__main__':print(json.dumps(measure(Path(sys.argv[1])),indent=2))

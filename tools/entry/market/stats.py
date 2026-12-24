"""Statistics in basis points of the original level. No assumption of simultaneous capital."""
import csv, json, sys, gzip, hashlib
from pathlib import Path
from collections import defaultdict, Counter
from statistics import fmean
from datetime import datetime, timezone
from history import HEADER, check
from math import fsum

UNKNOWN = {'order_unknown','both'}
FILLS = {'stop','target','end'}
SKIPS = {'early','no_confirm','outside','cross','expired','target_first'}
MODES = ('A','B','C','C_touch')


def pnl(row, key, penalty=0):
    state=row[key]
    if state in UNKNOWN:
        return None
    if state in SKIPS:
        return 0.
    check(state in FILLS, state)
    a, b, out, side = (int(row[k]) for k in ('L','next_open','exit','side'))
    entry=(b if key=='B' else a)*100
    # 4 bp of each executed notional, additional penalty per market leg.
    market=out+(entry if key in ('A','B') else 0)
    return (10000*side*(out-entry)-4*(out+entry)-penalty*market)/(100*a)


def avg(values):
    return round(fmean(values),6) if values else None


def measure(rows, mode):
    states=Counter(r[mode] for r in rows)
    v=[r[mode+'0'] for r in rows if r[mode+'0'] is not None]
    stressed=[r[mode+'5'] for r in rows if r[mode+'5'] is not None]
    return dict(known=len(v),unknown=len(rows)-len(v),
                entered=sum(states[k] for k in FILLS|{'both'}), states=dict(states),
                bp=avg(v),bp_stress=avg(stressed),worst_bp=round(min(v),6) if v else None)


def pair(rows,x,y):
    daily=defaultdict(list)
    parts=defaultdict(list)
    changes=[]
    stress=[]
    for r in rows:
        if r[x+'0'] is None or r[y+'0'] is None:
            continue
        d=r[x+'0']-r[y+'0']
        changes.append(d)
        stress.append(r[x+'5']-r[y+'5'])
        daily[r['day']].append(d)
        group=('entered' if r[x] in FILLS else r[x])
        parts[group].append(d)
    n=len(changes)
    total=fsum(changes)
    omit=[(total-fsum(v))/(n-len(v)) for v in daily.values() if len(v)<n]
    return dict(n=n,missing=len(rows)-n,delta=avg(changes),delta_stress=avg(stress),
                min_drop_day=round(min(omit),6) if omit else None,
                max_drop_day=round(max(omit),6) if omit else None,
                by_reason={g:dict(n=len(v),mean=avg(v),contribution=round(fsum(v)/n,6)) for g,v in parts.items()})


def report(rows):
    return dict(n=len(rows),**{m:measure(rows,m) for m in MODES},B_A=pair(rows,'B','A'),
                C_B=pair(rows,'C','B'),Ctouch_C=pair(rows,'C_touch','C'))


def analyse(source):
    raw=gzip.open(source,'rb').read() if source.suffix=='.gz' else source.read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    check(digest=='dc88253e9822feacf94f3f2b171edf47f3c113f39b289da9c329481260a593dc','history checksum')
    it=csv.DictReader(raw.decode().splitlines())
    check(it.fieldnames==HEADER,'header')
    groups=defaultdict(list)
    days=defaultdict(list)
    pairs=set()
    for r in it:
        direction={'1':'long','-1':'short'}[r['side']]
        k=(r['symbol'],r['T'],direction)
        check(k not in pairs,'duplicate')
        pairs.add(k)
        for m in MODES:
            for p in (0,5):
                r[m+str(p)]=pnl(r,m,p)
        r['day']=datetime.fromtimestamp(int(r['T'])/1000,timezone.utc).date().isoformat()
        groups[direction].append(r)
        groups[r['group']+'_'+direction].append(r)
        days[r['day']+'_'+direction].append(r)
    check(len(pairs)==47430 and len(days)==62,'coverage')
    return dict(csv_sha256=digest,unit='bp of A per known scenario, incl. skips',
                groups={g:report(v) for g,v in groups.items()},days={g:report(v) for g,v in sorted(days.items())})


if __name__=='__main__':
    result=analyse(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    for g,r in result['groups'].items():
        print(g,r['n'],[(k,r[k]['bp'],r[k]['bp_stress'],r[k]['unknown']) for k in MODES],
              [(k,r[k]['delta'],r[k]['min_drop_day'],r[k]['max_drop_day']) for k in ('B_A','C_B')])

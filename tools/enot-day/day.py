"""First 24 hours of HQ-VPS-04. Offline only. Python 3.11+."""
import argparse
import collections
import contextlib
import datetime as dt
import gzip
import hashlib
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path

DAY = 86400000
HOUR = 3600000
OI_REVIEW_MS = 100000
GIB = 1024**3
SYMBOLS = 'BTC ETH SOL XRP DOGE LINK'.split()


def iso(t):
    return dt.datetime.fromtimestamp(t / 1000, dt.timezone.utc).isoformat()


def largest_gap(times, start, end):
    stamps = [start, *sorted(times), end]
    return max(b-a for a, b in zip(stamps, stamps[1:]))


def p95(hist):
    goal = (95*sum(hist.values()) + 99)//100
    for lag, n in sorted(hist.items()):
        goal -= n
        if goal <= 0:
            return lag if abs(lag) <= 60000 else ('>60000' if lag > 0 else '<-60000')
    return None


@contextlib.contextmanager
def snapshot(source, manifest):
    # Read the same open file both times, including during a rolling rename.
    with tempfile.TemporaryDirectory() as tmp, source.open('rb') as packed:
        if hashlib.file_digest(packed,'sha256').hexdigest() != manifest['sha256']:
            raise ValueError('snapshot and manifest differ')
        packed.seek(0)
        path = Path(tmp)/'read.sqlite'
        remaining = shutil.disk_usage(tmp).free - GIB
        with gzip.GzipFile(fileobj=packed) as src, path.open('xb') as dst:
            while block := src.read(1024**2):
                remaining -= len(block)
                if remaining < 0:
                    raise ValueError('less than 1 GiB reserve in temp directory')
                dst.write(block)
        with contextlib.closing(sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True)) as db:
            db.execute('PRAGMA trusted_schema=OFF')
            db.execute('PRAGMA query_only=ON')
            if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                raise ValueError('SQLite quick_check')
            for key, sql in [
                ('series','SELECT k,count(*),max(id),max(id)-min(id)+1-count(*) FROM trades GROUP BY k ORDER BY k'),
                ('oi','SELECT k,count(*),max(received) FROM oi WHERE error IS NULL GROUP BY k ORDER BY k')]:
                if [list(x) for x in db.execute(sql)] != manifest[key]:
                    raise ValueError(key+' differs from manifest')
            yield db


def series(db, k, a, b):
    # Stream in primary-key order. Compare actual gaps to the complete snapshot,
    # independently of the reporting window. Retain receipt-time information.
    hist = collections.Counter()
    prev = first = last = None
    missing = rest = late = negative = n = 0
    by_minute = {}
    recorded = iter(db.execute('SELECT lo,hi FROM gaps WHERE k=? ORDER BY lo',(k,)))
    consistent = True
    for i, t, r, via in db.execute('SELECT id,t,received,via FROM trades WHERE k=? ORDER BY id',(k,)):
        if prev is not None and i != prev+1:
            missing += i-prev-1
            if next(recorded,None) != (prev+1,i-1):
                consistent = False
        prev = i
        if not a <= t < b:
            continue
        n += 1
        first = i if first is None else first
        last = i
        late += r >= b
        if via == 'rest':
            rest += 1
        elif via == 'ws':
            if a <= r < b:
                minute = (r-a)//60000
                lo, hi = by_minute.get(minute, (r,r))
                by_minute[minute] = (min(lo,r), max(hi,r))
                negative += r < t
                hist[max(-60001,min(60001,r-t))] += 1
        else:
            raise ValueError('unknown source')
    consistent = consistent and next(recorded,None) is None
    # Exact for pauses >= 60 s, even for out-of-order receipts. Shorter
    # within-minute pauses are intentionally not estimated.
    cursor = a
    pause = 0
    for minute in sorted(by_minute):
        lo, hi = by_minute[minute]
        pause = max(pause, lo-cursor)
        cursor = hi
    pause = max(pause, b-cursor)
    return dict(max_ws_pause_ge_60s_ms=pause if pause>=60000 else None,
                market='spot' if k<6 else 'um', symbol=SYMBOLS[k%6]+'USDT',
                events=n, rest=rest, arrived_after_window=late, ws_in_window=sum(hist.values()),
                ws_observed_minutes=len(by_minute), p95_raw_ms=p95(hist), negative_ws_lags=negative,
                span_minus_count=(last-first+1-n if n else None),
                snapshot_missing_ids=missing, snapshot_gaps_match=consistent)


def oi_stats(db, k, a, b):
    rows = db.execute('SELECT received,t,error FROM oi WHERE k=? AND received>=? AND received<? ORDER BY received',(k,a,b))
    valid = []
    stamps = set()
    ages = []
    failures = 0
    for r, t, err in rows:
        if err is not None or t is None:
            failures += 1
        else:
            valid.append(r)
            stamps.add(t)
            ages.append(r-t)
    return dict(symbol=SYMBOLS[k-6]+'USDT', good=len(valid), failed=failures,
                min_age_ms=min(ages,default=None), max_age_ms=max(ages,default=None),
                stale=sum(age >= OI_REVIEW_MS for age in ages),
                negative_age=sum(age < 0 for age in ages),
                repeated_times=len(valid)-len(stamps),
                distinct_exchange_times=len(stamps), max_silence_ms=largest_gap(valid,a,b))


def clock_stats(db, start, end):
    # Fixed hours relative to service start, including a partial last hour.
    hours = [dict(start_utc=iso(t), end_exclusive_utc=iso(min(t+HOUR,end)),
                  best={}, review=[]) for t in range(start,end,HOUR)]
    daily = {}
    sql = "SELECT at,detail FROM health WHERE kind='clock' AND at>=? AND at<? ORDER BY at"
    for at, detail in db.execute(sql,(start,end)):
        x = json.loads(detail)
        m = x['m']
        if x['rtt'] < 0:
            continue
        sample = dict(at=iso(at),rtt=x['rtt'],offset=x['offset'],half_rtt=x['rtt']/2)
        for best in (daily,hours[(at-start)//HOUR]['best']):
            if m not in best or sample['rtt'] < best[m]['rtt']:
                best[m] = sample
    for hour in hours:
        for m in ('spot','um'):
            x = hour['best'].get(m)
            if x is None or abs(x['offset'])+x['half_rtt'] > 100:
                hour['review'].append(m)
    return daily,hours


def report(db):
    start = db.execute("SELECT min(at) FROM health WHERE kind='start' AND detail='service'").fetchone()[0]
    if start is None:
        raise ValueError('no service start marker, refusing to call a pilot a day')
    times = [(at,json.loads(detail)) for at,detail in db.execute(
        "SELECT at,detail FROM health WHERE kind='health' AND at>=? ORDER BY at",(start,))]
    if not times or times[-1][0] <= start:
        raise ValueError('no observation interval')
    end = min(start+DAY,times[-1][0])
    full = end == start+DAY
    alerts = []
    if not full:
        alerts.append('PARTIAL_WINDOW')
    starts = [iso(t) for t, in db.execute(
        "SELECT at FROM health WHERE kind='start' AND detail='service' AND at>=? AND at<? ORDER BY at",
        (start,end))]
    if len(starts)>1:
        alerts.append('SERVICE_RESTART_REVIEW')
    health = [(t,x) for t,x in times if t <= end]
    heartbeat = largest_gap([t for t,_ in health],start,end)
    if heartbeat>90000:
        alerts.append('HEARTBEAT_GAP')
    rows = [series(db,k,start,end) for k in range(12)]
    oi = [oi_stats(db,k,start,end) for k in range(6,12)]
    if any(not x['ws_in_window'] for x in rows):
        alerts.append('SERIES_WITHOUT_WS')
    if any((x['max_ws_pause_ge_60s_ms'] or 0)>=180000 for x in rows):
        alerts.append('WS_SILENCE_REVIEW')
    if any(x['snapshot_missing_ids'] or not x['snapshot_gaps_match'] or x['span_minus_count'] for x in rows):
        alerts.append('CHECK_IDS')
    if any(x['failed'] or not x['good'] or x['max_silence_ms']>=OI_REVIEW_MS for x in oi):
        alerts.append('OI_INCOMPLETE')
    if any(x['stale'] or x['negative_age'] or 2*x['repeated_times']>x['good'] for x in oi):
        alerts.append('OI_AGE_REVIEW')
    if any(x['negative_ws_lags'] for x in rows):
        alerts.append('NEGATIVE_LAG')
    kinds = dict(db.execute('SELECT kind,count(*) FROM health WHERE at>=? AND at<? GROUP BY kind',(start,end)))
    clocks, hours = clock_stats(db,start,end)
    if any(h['review'] for h in hours):
        alerts.append('CLOCK_100MS_UNCONFIRMED')
    if not health:
        raise ValueError('first heartbeat outside window')
    t0,first = health[0]
    t1,last = health[-1]
    growth = last['bytes']-first['bytes']
    storage = dict(sample_ms=t1-t0, growth_bytes=growth, last_logical_bytes=last['bytes'],
                   last_free_bytes=last['free'], min_free_bytes=min(x['free'] for t,x in health),
                   peak_sampled_rss=max(x['rss'] for t,x in health), wal_bytes=None,
                   backup_margin_bytes=last['free']-2*last['bytes']-6*GIB)
    if storage['backup_margin_bytes']<0:
        alerts.append('SNAPSHOT_RESERVE')
    if full and t1-t0 >= DAY-120000 and growth>0 and heartbeat<=90000:
        per_day = (growth*DAY+t1-t0-1)//(t1-t0)
        # 60 days total. Allow one previous snapshot as large as the DB,
        # the working DB, and 2x DB free for the backup.py precondition.
        need = 4*(first['bytes']+60*per_day)+6*GIB
        storage.update(projected_daily_bytes=per_day,
                       scenario_60d_margin_bytes=first['free']+first['bytes']-need)
        if storage['scenario_60d_margin_bytes']<0:
            alerts.append('SIXTY_DAY_SCENARIO_SHORT')
    else:
        storage['scenario_60d_margin_bytes']=None
    return dict(start_utc=iso(start),end_exclusive_utc=iso(end),elapsed_ms=end-start,
                window='24h' if full else 'partial',flags=alerts,
                longest_heartbeat_gap_ms=heartbeat,health_counts=kinds,storage=storage,
                service_starts_utc=starts,clock_hours=hours,
                best_clock_samples_ms=clocks,series=rows,oi=oi)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backup_dir',type=Path)
    folder=parser.parse_args().backup_dir
    meta=json.loads((folder/'verified.json').read_text(encoding='utf-8-sig'))
    with snapshot(folder/'flow.sqlite.gz',meta) as conn:
        print(json.dumps(report(conn),indent=2,allow_nan=False))

"""Audit an off-server EnotFlow snapshot. Never change the source. Python 3.11+."""
import argparse, gzip, hashlib, json, shutil, sqlite3, tempfile, time
from pathlib import Path

MiB=1024**2

def check(condition, why):
    if not condition:
        raise ValueError(why)

def capacity(first,last):
    dt=last['checked_at']-first['checked_at']
    check(dt>0, "need distinct times")
    def margin(x):
        check(all(type(x[k]) is int and x[k]>=0 for k in ('db_mib','free_mib')), "bad sizes")
        return x['free_mib']-2*x['db_mib']-6144
    left=margin(last)
    used=margin(first)-left
    return dict(hours=dt/3600,db_mib_per_day=(last['db_mib']-first['db_mib'])*86400/dt,
                margin_mib=left,days=0 if left<=0 else (left*dt/(used*86400) if used>0 else None),
                partial=dt<86400,backup_age_s=last.get('backup_age_s'))

def audit(folder,now=None):
    folder=Path(folder)
    packed=folder/'flow.sqlite.gz'
    m=json.loads((folder/'verified.json').read_text(encoding='utf8'))
    age=(time.time() if now is None else now)-m['time']
    check(age>=0,"clock mismatch")
    with tempfile.TemporaryDirectory() as tmp, packed.open('rb') as raw:
        check(hashlib.file_digest(raw,'sha256').hexdigest()==m['sha256'],'archive digest')
        raw.seek(0)
        db=Path(tmp)/'restore.sqlite'
        with gzip.GzipFile(fileobj=raw,mode='rb') as src, db.open('xb') as dst:
            for block in iter(lambda:src.read(MiB),b''):
                check(shutil.disk_usage(tmp).free>1025*MiB,'temporary disk reserve')
                dst.write(block)
        con=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            con.execute('PRAGMA trusted_schema=OFF')
            check(con.execute('pragma quick_check').fetchall()==[('ok',)],'quick_check')
            def rows(sql):return [list(x) for x in con.execute(sql)]
            trade=rows('select k,count(*),max(id),max(id)-min(id)+1-count(*) from trades group by k order by k')
            oi=rows('select k,count(*),max(received) from oi where error is null group by k order by k')
            check([x[0] for x in trade]==list(range(12)), 'legacy trade codes')
            check([x[0] for x in oi]==list(range(6,12)), 'legacy OI codes')
            check(trade==m['series'] and oi==m['oi'],'manifest mismatch')
            gaps=rows('select k,lo,hi from gaps order by k,lo')
            check(not gaps and all(x[3]==0 for x in trade),'unresolved trade gaps')
            return dict(layout='legacy-6',age_s=int(age),stale=age>=93600,
                        trade_rows=sum(x[1] for x in trade),oi_rows=sum(x[1] for x in oi),
                        restored_bytes=db.stat().st_size)
        finally: con.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--copy',type=Path)
    p.add_argument('--compare',type=Path,nargs=2)
    a=p.parse_args()
    if not(a.copy or a.compare):p.error('specify --copy FOLDER or --compare FIRST LAST')
    if a.compare: print(json.dumps(capacity(*(json.loads(f.read_text(encoding="utf8")) for f in a.compare))))
    if a.copy:
        r=audit(a.copy)
        print(json.dumps(r))
        if r['stale']: raise SystemExit(2)

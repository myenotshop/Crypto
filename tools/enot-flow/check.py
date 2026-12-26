import json, sqlite3, time, shutil
from pathlib import Path
db=sqlite3.connect("file:flow.sqlite?mode=ro",uri=True)
db.execute("BEGIN")
now=int(time.time()*1000)
def ages(table,keys):
    return [round((now-(db.execute(f"SELECT received FROM {table} WHERE k=? ORDER BY "+("id" if table=="trades" else "received")+" DESC LIMIT 1",(k,)).fetchone() or [0])[0])/1000) for k in keys]
t=ages("trades",range(12))
oi=ages("oi",range(6,12))
bad=sum(1 for k in range(6,12) if db.execute("SELECT error FROM oi WHERE k=? ORDER BY received DESC LIMIT 1",(k,)).fetchone()!= (None,))
gaps=db.execute("SELECT count(*),coalesce(sum(hi-lo+1),0) FROM gaps").fetchone()
free=shutil.disk_usage(".").free
backup=Path("flow.sqlite.gz")
age=int(time.time()-backup.stat().st_mtime) if backup.exists() else None
print(json.dumps(dict(trade_age_s=t,oi_age_s=oi,oi_errors=bad,gaps=gaps,free_bytes=free,db_bytes=Path("flow.sqlite").stat().st_size,backup_age_s=age)))
raise SystemExit(0 if max(t)<180 and max(oi)<100 and not bad and not gaps[0] and free>7*1024**3 and age is not None and age<93600 else 1)

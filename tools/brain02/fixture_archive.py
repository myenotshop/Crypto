"""Isolated QA archive only. Never a market-training datastore.
python -B fixture_archive.py verified-export.json qa-only.sqlite
"""
import argparse,hashlib,json,sqlite3
from pathlib import Path
from mono_gate import canonical,check_window

MAX_BYTES=16*1024*1024
MAX_RECORDS=10000

def need(ok,why):
    if not ok:raise ValueError(why)

def validate(package):
    need(isinstance(package,dict) and set(package)=={"summary","records","sha256"},"package")
    payload={k:package[k] for k in ("summary","records")}
    digest=hashlib.sha256(canonical(payload).encode()).hexdigest()
    need(digest==package["sha256"],"digest")
    s,rows=package["summary"],package["records"]
    need(isinstance(s,dict) and s.get("version")==1 and s.get("mode")=="fixture_audit","mode")
    need(s.get("quarantined")==0 and s.get("eligible_for_market_training")==0 and s.get("errors")==[],"quarantine or eligibility")
    need(isinstance(rows,list) and len(rows)<=MAX_RECORDS and s.get("verified")==len(rows) and s.get("decisions")==len(rows),"count")
    ids=set();counts={"empty":0,"partial":0,"observed_only":0}
    for r in rows:
        need(isinstance(r,dict) and set(r)-{"untracked"}=={"decision_id","source_mode","training_eligible","outcome","coverage","fields","binding","decision_mono","through","flags","missing","observations"},"record structure")
        need(r["source_mode"]=="fixture" and r["training_eligible"] is False and r["outcome"] is None and r["binding"].get("mode")=="fixture","non-fixture or learning enabled")
        rid=r["decision_id"];need(isinstance(rid,str) and 0<len(rid)<=80 and rid not in ids,"decision id");ids.add(rid)
        need(r["coverage"] in counts,"coverage");counts[r["coverage"]]+=1
        need(all(isinstance(r[x],list) for x in ("flags","missing","observations")),"record arrays")
        need(r["coverage"]==("partial" if r["flags"] or r["missing"] else "observed_only" if r["observations"] else "empty"),"coverage contradiction")
        check_window(r["binding"].get("through"),r["through"],[e["seq"] for e in r["observations"]],r["missing"],r["flags"],r.get("untracked"))
    need(s.get("coverage")==counts,"coverage count")
    return digest,rows

def ingest(package,path):
    digest,rows=validate(package)
    db=sqlite3.connect(path)
    try:
        db.execute("PRAGMA synchronous=FULL");db.execute("BEGIN IMMEDIATE")
        try:
            tables={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            expected={"archive_meta","fixture_decisions","fixture_exports"}
            if not tables:
                db.execute("CREATE TABLE archive_meta(kind TEXT PRIMARY KEY CHECK(kind='fixture_only'))")
                db.execute("INSERT INTO archive_meta VALUES('fixture_only')")
                db.execute("CREATE TABLE fixture_decisions(id TEXT PRIMARY KEY,body TEXT NOT NULL)")
                db.execute("CREATE TABLE fixture_exports(sha256 TEXT PRIMARY KEY,record_count INTEGER NOT NULL)")
            else:
                need(tables==expected,"not a dedicated fixture archive")
                need(db.execute("SELECT kind FROM archive_meta").fetchall()==[("fixture_only",)],"archive kind")
            created=0
            for r in rows:
                body=canonical(r);rid=r["decision_id"]
                old=db.execute("SELECT body FROM fixture_decisions WHERE id=?",(rid,)).fetchone()
                if old:need(old[0]==body,"fixture decision conflict")
                else:db.execute("INSERT INTO fixture_decisions VALUES(?,?)",(rid,body));created+=1
            old=db.execute("SELECT record_count FROM fixture_exports WHERE sha256=?",(digest,)).fetchone()
            if old:need(old[0]==len(rows),"export conflict")
            else:db.execute("INSERT INTO fixture_exports VALUES(?,?)",(digest,len(rows)))
            db.commit()
            return {"archive":"fixture_only","new":created,"duplicate":len(rows)-created,"market_training_imported":0,"sha256":digest}
        except BaseException:db.rollback();raise
    finally:db.close()

def read(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
    need(len(raw)<=MAX_BYTES,"export too large")
    return json.loads(raw)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("export");p.add_argument("archive");a=p.parse_args()
    need(Path(a.export).resolve()!=Path(a.archive).resolve(),"export and archive must be different")
    print(canonical(ingest(read(a.export),a.archive)))

"""Isolated QA archive only. Never a market-training datastore.
python -B fixture_archive.py verified-export.json qa-only.sqlite --source trusted-fixture.sqlite
Without --source only structural validation is performed. Never use a supplied
database as its own independent reference. Use a trusted local ledger snapshot.
"""
import argparse,hashlib,json,os,sqlite3,tempfile
from pathlib import Path
from audit_ledger import audit
from integration_app import validate_card
from link_m1 import binding_source
from mono_gate import browser_time,canonical,check_window

MAX_BYTES=16*1024*1024
MAX_RECORDS=10000

def need(ok,why):
    if not ok:raise ValueError(why)

SUMMARY={"version","mode","decisions","verified","quarantined","rejected_attempts","coverage","eligible_for_market_training","errors"}
BINDING={"source","mode","tab","stream","through","symbol"}
SAME=BINDING-{"through"}
EVENT=SAME|{"seq","tick"}
EVENT_MORE={"interval","status","dir","bar"}
TICK={"origin","received","local"}
TICK_MORE={"exchange","lastExchange","price","reason","frame","domMs","frameMs"}
REASONS={"missing","server_restart","durability_unknown","equal_time","late","client_ack_unknown","client_ack_invalid","cursor_conflict","selection_unknown"}
SCHEMA={
 "archive_meta":"CREATE TABLE archive_meta(kind TEXT PRIMARY KEY CHECK(kind='fixture_only'))",
 "fixture_decisions":"CREATE TABLE fixture_decisions(id TEXT PRIMARY KEY,body TEXT NOT NULL)",
 "fixture_exports":"CREATE TABLE fixture_exports(sha256 TEXT PRIMARY KEY,record_count INTEGER NOT NULL)"}

def keys(x,required,optional,why):
    need(isinstance(x,dict) and required<=set(x)<=required|optional,why)

def flat(x,names,why):
    # Short scalars only: no nested payload and no room for a 64-character token.
    need(all(x[k] is None or type(x[k]) in (int,float) or type(x[k]) is str and len(x[k])<=60 for k in names if k in x),why)

def check_fields(f):
    if f is None:return
    if isinstance(f,dict) and "schema" in f:return validate_card(f)
    keys(f,{"action"},{"reason"},"card fields")
    need(f["action"] in ("idea","pass","unknown") and isinstance(f.get("reason",""),str) and len(f.get("reason",""))<=1000,"card fields")

def check_observations(r):
    """The digest proves nothing about content. Recheck every relation the export still carries."""
    b=r["binding"];keys(b,BINDING,set(),"binding structure")
    need(isinstance(b["symbol"],str) and 0<len(b["symbol"])<=40,"binding symbol")
    binding_source(b,b["symbol"],"fixture")
    need(browser_time(r["decision_mono"]),"decision time")
    unknown="selection_unknown" in r["flags"]
    for m in r["missing"]:
        keys(m,{"seq","reason"},set(),"missing structure")
        need(isinstance(m["reason"],str) and m["reason"] in REASONS and (m["reason"]=="selection_unknown")==unknown,"missing reason")
    last=None
    for e in r["observations"]:
        keys(e,EVENT,EVENT_MORE,"observation structure");keys(e["tick"],TICK,TICK_MORE,"tick structure")
        flat(e,EVENT_MORE,"observation value");flat(e["tick"],TICK_MORE,"tick value")
        need(all(type(e[k]) is type(b[k]) and e[k]==b[k] for k in SAME),"observation binding")
        t=e["tick"];need(all(browser_time(t[k]) for k in TICK),"tick time")
        need(t["received"]<r["decision_mono"],"observation not before decision")
        need(last is None or e["seq"]>last["seq"] and t["received"]>=last["tick"]["received"] and t["origin"]==last["tick"]["origin"],"observation order or origin")
        last=e

def validate(package):
    try:return check_package(package)
    except (TypeError,KeyError,AttributeError,OverflowError,RecursionError) as e:raise ValueError("malformed export") from e

def check_package(package):
    need(isinstance(package,dict) and set(package)=={"summary","records","sha256"},"package")
    payload={k:package[k] for k in ("summary","records")}
    digest=hashlib.sha256(canonical(payload).encode()).hexdigest()
    need(digest==package["sha256"],"digest")
    s,rows=package["summary"],package["records"]
    keys(s,SUMMARY,set(),"summary structure")
    need(all(type(s[k]) is int and s[k]>=0 for k in ("version","decisions","verified","quarantined","rejected_attempts","eligible_for_market_training")),"summary numbers")
    need(s.get("version")==1 and s.get("mode")=="fixture_audit","mode")
    need(s.get("quarantined")==0 and s.get("eligible_for_market_training")==0 and s.get("errors")==[],"quarantine or eligibility")
    need(isinstance(rows,list) and len(rows)<=MAX_RECORDS and s.get("verified")==len(rows) and s.get("decisions")==len(rows),"count")
    ids=set();counts={"empty":0,"partial":0,"observed_only":0}
    for r in rows:
        need(isinstance(r,dict) and set(r)-{"untracked"}=={"decision_id","source_mode","training_eligible","outcome","coverage","fields","binding","decision_mono","through","flags","missing","observations"},"record structure")
        need(r["source_mode"]=="fixture" and r["training_eligible"] is False and r["outcome"] is None and r["binding"].get("mode")=="fixture","non-fixture or learning enabled")
        if "untracked" in r:
            keys(r["untracked"],{"from","to"},set(),"untracked")
            need(all(type(n) is int for n in r["untracked"].values()),"untracked numbers")
        check_fields(r["fields"])
        rid=r["decision_id"];need(isinstance(rid,str) and 0<len(rid)<=80 and rid not in ids,"decision id");ids.add(rid)
        need(r["coverage"] in counts,"coverage");counts[r["coverage"]]+=1
        need(all(isinstance(r[x],list) for x in ("flags","missing","observations")),"record arrays")
        need(r["coverage"]==("partial" if r["flags"] or r["missing"] else "observed_only" if r["observations"] else "empty"),"coverage contradiction")
        check_window(r["binding"].get("through"),r["through"],[e["seq"] for e in r["observations"]],r["missing"],r["flags"],r.get("untracked"))
        check_observations(r)
    need(s["coverage"]==counts and all(type(n) is int for n in s["coverage"].values()),"coverage count")
    return digest,rows

def check_schema(db):
    expected={("table",n,n,q) for n,q in SCHEMA.items()}
    expected.update(("index",f"sqlite_autoindex_{n}_1",n,None) for n in SCHEMA)
    found=db.execute("SELECT type,name,tbl_name,sql FROM sqlite_master").fetchall()
    need(len(found)==len(expected) and set(found)==expected,"not a dedicated fixture archive")
    need(db.execute("SELECT kind FROM archive_meta").fetchall()==[("fixture_only",)],"archive kind")

def prepare(path):
    """Publish a complete empty archive, or prove the existing file is one without writing to it."""
    path=Path(path)
    need(not path.is_symlink(),"archive must not be a symlink")
    path=path.resolve()
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=path.parent,prefix=".qa-archive-") as d:
            new=Path(d)/"new.sqlite";db=sqlite3.connect(new)
            try:
                with db:
                    for sql in SCHEMA.values():db.execute(sql)
                    db.execute("INSERT INTO archive_meta VALUES('fixture_only')")
            finally:db.close()
            try:os.link(new,path) # atomic, never replaces a file that appeared meanwhile
            except FileExistsError:pass
    need(path.is_file(),"not a regular archive")
    with path.open("rb") as f:head=f.read(20)
    # Bytes 18-19 are 1 for a rollback journal. A WAL file is never ours and must not be opened for writing.
    need(head[:16]==b"SQLite format 3\0" and head[18:20]==b"\1\1","not a dedicated fixture archive")
    db=sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)
    try:check_schema(db)
    except sqlite3.DatabaseError as e:raise ValueError("not a dedicated fixture archive") from e
    finally:db.close()
    return path

def ingest(package,path):
    digest,rows=validate(package)
    db=sqlite3.connect(prepare(path).as_uri()+"?mode=rw",uri=True)
    try:
        db.execute("PRAGMA synchronous=FULL");db.execute("BEGIN IMMEDIATE")
        try:
            check_schema(db)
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
            return {"archive":"fixture_only","new":created,"duplicate":len(rows)-created,"market_training_imported":0,"sha256":digest,"source_checked":False}
        except BaseException:db.rollback();raise
    finally:db.close()

def ingest_verified(package,source,path):
    """Verify one complete export against one local read transaction before any archive IO.

    This attests only to the incoming batch at snapshot time, not to older archive
    entries, the identity of the ledger producer or future changes in the ledger.
    """
    validate(package)
    src=Path(source).resolve(strict=True)
    dest=Path(path).resolve()
    need(src.is_file() and (not dest.exists() or not dest.samefile(src)),"separate source required")
    # Neither DB may be the other's SQLite sidecar, even if it does not yet exist.
    suffixes=("", "-wal", "-shm", "-journal")
    need({str(src)+s for s in suffixes}.isdisjoint(str(dest)+s for s in suffixes),"overlapping database paths")
    snapshot=audit(src)
    need(not snapshot["summary"]["quarantined"],"source has quarantined decisions")
    need(canonical(snapshot)==canonical(package),"export differs from local audit snapshot")
    # Never re-read a caller-owned mutable batch after matching the snapshot.
    return ingest(snapshot,path)|{"source_checked":True}

def read(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
    need(len(raw)<=MAX_BYTES,"export too large")
    def unique(pairs):
        need(len({k for k,_ in pairs})==len(pairs),"duplicate key")
        return dict(pairs)
    return json.loads(raw,object_pairs_hook=unique)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("export");p.add_argument("archive")
    p.add_argument("--source",help="trusted local fixture ledger for full comparison (otherwise structure only)")
    a=p.parse_args()
    need(Path(a.export).resolve()!=Path(a.archive).resolve(),"export and archive must be different")
    package=read(a.export)
    print(canonical(ingest_verified(package,a.source,a.archive) if a.source is not None else ingest(package,a.archive)))

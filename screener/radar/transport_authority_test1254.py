"""Own isolated synthetic process test for T. No sockets or external traffic."""
from __future__ import annotations
import concurrent.futures
import hashlib
import os
from pathlib import Path
import selectors
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
from transport_authority1254 import Authority, Denied, Observation, classify, provision_synthetic

def worker():
    d, mode = sys.argv[2:4]
    a = Authority(d, lock_timeout=0.15)
    hits = 0
    def send():
        nonlocal hits
        hits += 1
        print("DISPATCH", flush=True)
        if mode == "pending":
            time.sleep(60)
        if mode == "slow":
            time.sleep(2)
        return Observation(503, "40", headers_complete=True) if mode == "known" else Observation(200)
    if mode == "tx_before_commit":
        # Own fault-injection: no synthetic dispatch, transaction has not committed.
        with a._exclusive(lambda: False) as lid, a._db(lid) as (db,did):
            from transport_authority1254 import _make,_insert
            s=a._read(db)
            db.execute("BEGIN IMMEDIATE")
            _insert(db,_make(s.seq+1,s.epoch,"pending",0,"before-dispatch",s.digest))
            print("UNCOMMITTED",flush=True)
            time.sleep(60)
    elif mode == "committed_before_dispatch":
        with a._exclusive(lambda: False) as lid, a._db(lid) as (db,did):
            s=a._read(db)
            a._append(db,s,"pending",0,"before-dispatch",did,lid)
            print("COMMITTED_PENDING",flush=True)
            time.sleep(60)
    else:
        try:
            r = a.run_synthetic(send)
            print("DONE", r.status, flush=True)
            if mode in ("settled", "known"):
                time.sleep(60)
        except Denied as e:
            print("DENIED",e.reason,flush=True)
    return 0

if len(sys.argv)>1 and sys.argv[1]=="worker":
    raise SystemExit(worker())

count=0
def ok(label, condition):
    global count
    assert condition, label
    count += 1
    print("PASS",label,flush=True)
def denied(fn, reason):
    try:
        fn()
    except Denied as e:
        return e.reason==reason
    return False

def spawn(d,mode):
    return subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "worker", str(d), mode],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
def read_until(p, want):
    # Avoid text buffering ambiguity: worker writes one line then delays.
    # poll stdout in binary chunks at fd level and retain pending bytes.
    selector=selectors.DefaultSelector(); selector.register(p.stdout,selectors.EVENT_READ)
    data=getattr(p,"_buf",b""); end=time.monotonic()+8
    try:
        while True:
            while b"\n" in data:
                line,data=data.split(b"\n",1)
                p._buf=data
                if want=="DENIED" and line.startswith(b"DISPATCH"): raise AssertionError("unexpected peer dispatch")
                if line.decode().startswith(want):
                    return line.decode()
            rem=end-time.monotonic()
            if rem<=0 or not selector.select(rem):
                raise AssertionError(f"missing worker marker {want}")
            b=os.read(p.stdout.fileno(),4096)
            if not b:
                raise AssertionError(f"worker exited before {want}: {p.stderr.read()}")
            data+=b
    finally:
        selector.close()
def kill(p):
    p.send_signal(signal.SIGKILL)
    assert p.wait(timeout=5)==-signal.SIGKILL
    p.stdout.close();p.stderr.close()
def cleanup(p):
    if p.poll() is None:
        p.kill();p.wait(timeout=5)
    p.stdout.close();p.stderr.close()

def main():
    # Same epoch and larger seq is NOT sufficient to trust an older snapshot.
    witness={"epoch":"E","seq":2,"kind":"ready"}
    rolled={"epoch":"E","seq":4,"kind":"ready"}
    actual={"epoch":"E","seq":6,"kind":"unknown"}
    relaxed=lambda db,w: db["epoch"]==w["epoch"] and db["seq"]>w["seq"] and db["kind"]=="ready"
    ok("W1 proposed newer-IDB rule permits rolled-back ready vs later unknown", relaxed(rolled,witness) and actual["seq"]>rolled["seq"])
    for st in (500,502,503,504,599):
        ok(f"raw confirmed no RA {st} floor",classify(Observation(st,headers_complete=True))==("hold",20000,f"http-{st}"))
        ok(f"filtered absent RA {st} unknown",classify(Observation(st))[0]=="unknown")
        ok(f"visible RA {st} 40s",classify(Observation(st,"40"))[1]==40000)
    ok("429 requires RA even raw absence",classify(Observation(429,headers_complete=True))[0]=="unknown")
    ok("429 RA2 floor120s",classify(Observation(429,"2"))[1]==120000)
    ok("absolute RA needs canonical server date",classify(Observation(503,"Tue, 29 Dec 2026 07:01:00 GMT","Tue, 29 Dec 2026 07:00:00 GMT"))[1]==60000)
    ok("absolute unknown date refuses",classify(Observation(503,"Tue, 29 Dec 2026 07:01:00 GMT"))[0]=="unknown")
    ok("451/redirect sticky",all(classify(Observation(s))[0]=="unknown" for s in (401,403,451,302)))
    ok("invalid numeric/OWS headers unknown",all(classify(Observation(503,s))[0]=="unknown" for s in ("1.5","\u00a030","-1","9999999999999999999","")))
    ok("header unknown not floor",classify(None)[0]=="unknown")
    with tempfile.TemporaryDirectory(prefix="enot-T1254-") as tmp:
        root=Path(tmp)
        d=provision_synthetic(root/"normal")
        a=Authority(d)
        ok("strict ready positive, SQLite durable pending before callback",
           a.run_synthetic(lambda: Observation(200) if sqlite3.connect(d/"gate.sqlite").execute("SELECT kind FROM events ORDER BY seq DESC LIMIT 1").fetchone()[0]=="pending" else Observation(451)).status==200)
        ok("normal outcome committed",a.inspect().kind=="ready" and a.inspect().seq==2)
        ok("existing directory cannot reprovision",denied(lambda:provision_synthetic(d),"synthetic-provision-refused"))
        # Spawn distinct actual OS processes; gate serializes each. Callback records
        # begin/end via stdout, with first owner holding long enough for other timeout.
        p=spawn(d,"slow")
        try:
            read_until(p,"DISPATCH")
            q=spawn(d,"normal")
            try:
                ok("actual peer queue timeout, no second synthetic dispatch",read_until(q,"DENIED")=="DENIED queue-timeout")
                ok("peer exit 0",q.wait(timeout=5)==0)
            finally: cleanup(q)
            read_until(p,"DONE");ok("first process completed",p.wait(timeout=5)==0)
        finally: cleanup(p)
        ok("queue timeout did not poison state",Authority(d).run_synthetic(lambda:Observation(200)).status==200)
        # Durable settled result after SIGKILL. Distinct new process, three repeats.
        for i in range(3):
            d=provision_synthetic(root/f"settled-{i}")
            p=spawn(d,"settled")
            try:
                read_until(p,"DISPATCH");read_until(p,"DONE");kill(p)
            finally:
                if p.poll() is None: cleanup(p)
            q=spawn(d,"normal")
            try:
                read_until(q,"DISPATCH");ok(f"actual settled-200 kill {i}: fresh process can complete",read_until(q,"DONE")=="DONE 200" and q.wait(timeout=5)==0)
            finally: cleanup(q)
        # Known hold survives SIGKILL; new observer waits full monotonic 40 seconds.
        # The block immediately after crash is real; duration progression is a fake clock.
        for i in range(3):
            d=provision_synthetic(root/f"known-{i}")
            p=spawn(d,"known")
            try:
                read_until(p,"DISPATCH");read_until(p,"DONE");kill(p)
            finally:
                if p.poll() is None: cleanup(p)
            q=spawn(d,"normal")
            try: ok(f"actual known-503 kill {i}: peer blocks",read_until(q,"DENIED")=="DENIED hold" and q.wait(timeout=5)==0)
            finally: cleanup(q)
            t=[100.]; g=Authority(d,mono=lambda:t[0]); hits=[]
            send=lambda:(hits.append(1),Observation(200))[1]
            ok(f"known full new observer duration model {i}",denied(lambda:g.run_synthetic(send),"hold"))
            t[0]=139.999
            ok(f"known duration 1ms before model {i}",denied(lambda:g.run_synthetic(send),"hold") and not hits)
            t[0]=140.
            ok(f"known duration complete model {i}",g.run_synthetic(send).status==200 and len(hits)==1)
        # Real 20s wait after a known response (no simulated clock).
        d=provision_synthetic(root/"real-hold"); g=Authority(d)
        g.run_synthetic(lambda:Observation(503,"2")); peer=Authority(d)
        mark=time.monotonic()
        ok("real new observer initial hold",denied(lambda:peer.run_synthetic(lambda:Observation(200)),"hold"))
        time.sleep(20.02)
        ok("real full monotonic 20s after observation",peer.run_synthetic(lambda:Observation(200)).status==200 and time.monotonic()-mark>=20)
        # Kill prior to final outcome; never guess recovery.
        for mode,marker,expected in [("pending","DISPATCH","unknown:lost-owner-pending"),("committed_before_dispatch","COMMITTED_PENDING","unknown:lost-owner-pending"),("tx_before_commit","UNCOMMITTED",None)]:
            for i in range(3):
                d=provision_synthetic(root/f"{mode}-{i}")
                p=spawn(d,mode)
                try:
                    read_until(p,marker);kill(p)
                finally:
                    if p.poll() is None: cleanup(p)
                q=spawn(d,"normal")
                try:
                    if expected:
                        ok(f"{mode} kill {i}: no peer dispatch",read_until(q,"DENIED")==f"DENIED {expected}" and q.wait(timeout=5)==0)
                        ok(f"{mode} kill {i}: sticky persisted",Authority(d).inspect().kind=="unknown")
                    else:
                        read_until(q,"DISPATCH")
                        ok(f"{mode} kill {i}: rollback no-send transaction then normal",read_until(q,"DONE")=="DONE 200" and q.wait(timeout=5)==0)
                finally: cleanup(q)
        # Cancellation, opaque and storage fault.
        d=provision_synthetic(root/"cancel"); g=Authority(d); hits=[]; flag=[False]
        ok("cancelled before dispatch",denied(lambda:g.run_synthetic(lambda:hits.append(1),cancelled=lambda:True),"intent-cancelled") and not hits)
        def cancel_after():
            flag[0]=True; hits.append(1)
            return Observation(503,"40")
        g.run_synthetic(cancel_after,cancelled=lambda:flag[0])
        ok("cancel after dispatch retains true hold",g.inspect().kind=="hold" and len(hits)==1)
        d=provision_synthetic(root/"opaque"); g=Authority(d)
        def broken(): raise OSError("synthetic lost response")
        ok("transport failure durable unknown",denied(lambda:g.run_synthetic(broken),"unknown:transport-opaque") and Authority(d).inspect().kind=="unknown")
        for mode in ("missing-db","missing-lock","corrupt","missing-row","modified-chain"):
            d=provision_synthetic(root/mode)
            g=Authority(d);g.run_synthetic(lambda:Observation(503,"40"))
            if mode=="missing-db": (d/"gate.sqlite").unlink()
            elif mode=="missing-lock": (d/"owner.lock").unlink()
            elif mode=="corrupt": (d/"gate.sqlite").write_bytes(b"broken")
            else:
                db=sqlite3.connect(d/"gate.sqlite")
                if mode=="missing-row": db.execute("DELETE FROM events")
                else: db.execute("UPDATE events SET kind='ready',duration_ms=0 WHERE seq=2")
                db.commit();db.close()
            sent=[]
            try: Authority(d).run_synthetic(lambda:sent.append(1))
            except Denied: pass
            else: raise AssertionError(mode)
            ok("fail closed "+mode,not sent)
        d=provision_synthetic(root/"rollback"); g=Authority(d); old=(d/"gate.sqlite").read_bytes()
        g.run_synthetic(lambda:Observation(503,"40"))
        (d/"gate.sqlite").write_bytes(old)
        ok("live owner sees full valid rollback",denied(lambda:g.run_synthetic(lambda:Observation(200)),"authority-rollback-or-replacement"))
        # Explicitly witness impossibility; this is not a safety PASS.
        h=Authority(d); r=h.run_synthetic(lambda:Observation(200))
        print("LIMITATION valid prior DB rollback fresh process allows",r.status,flush=True)
        assert r.status==200
        absent=root/"not-created"
        ok("missing authority never auto-created",denied(lambda:Authority(absent).run_synthetic(lambda:Observation(200)),"authority-file-unavailable") and not absent.exists())
    print(f"T actual SQLite/local OS lock + synthetic callback tests {count}/{count}; one explicit rollback limitation",flush=True)

if __name__=="__main__":
    main()

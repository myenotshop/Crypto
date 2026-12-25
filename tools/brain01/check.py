"""Synthetic examples only. Exercise recording, not trading."""
import copy
import json
import tempfile
from pathlib import Path
from journal import append, connect

T=1798243200000
def row(key,kind,delta,symbol="TEST-A",attempt=0,**data):
    return dict(id=key,session="demo-01",mode="fixture",idea="demo-"+symbol,attempt=attempt,
                symbol=symbol,kind=kind,at_ms=T+delta,**data)
def obs(ms,v):
    return dict(source="synthetic",event_ms=T+ms-10,available_ms=T+ms,status="ok",value=v)
def dec(key,ms,n,act,reason,symbol="TEST-A",price=100):
    inputs=dict(price=obs(ms-20,price),oi=dict(source="synthetic",event_ms=None,available_ms=None,status="missing",value=None))
    if ms>1200:
        inputs["oi"]=obs(1200,55)
        inputs["oi"]["event_ms"]=T+100
    return row(key,"decision",ms,symbol,n,actor="rules-demo",rules="demo-v1",setup="fixture",
               scan="s",inputs=inputs,action=act,why=reason,invalidation="demo boundary",
               horizon_ms=3600000,plan=dict(side="long",entry=100,stop=99,target=102,qty=2,expires_ms=T+ms+5000) if act=="plan" else None)
def exe(key,ms,n,kind,q,rem,p):
    return row(key,"execution",ms,attempt=n,decision="p"+str(n),evidence_ref="demo:"+key,
               event=kind,qty=q,remaining=rem,price=p,fee=0 if kind.startswith("fill") else None)
events=[
 row("s","scan",0,"ALL",coverage="manual",universe_ref="demo:slice1",source="synthetic",candidates=["TEST-A","TEST-B","TEST-C"]),
 dec("w",200,0,"wait","trigger pending"),
 dec("b",220,0,"unknown","required OI absent","TEST-B"),
 dec("c",240,0,"pass","outside setup","TEST-C"),
 dec("p1",1000,1,"plan","price trigger, OI optional"),
 exe("a1",1010,1,"submitted",2,None,None),exe("f1",1100,1,"fill_in",2,2,100),
 exe("sl1",1110,1,"stop_seen",2,2,99), exe("x1",1800,1,"fill_out",2,0,99),
 dec("p2",2200,2,"plan","second trigger recorded separately"),
 exe("a2",2210,2,"submitted",2,None,None),exe("f2",2400,2,"fill_in",1,1,100),
 exe("sl2",2410,2,"stop_seen",1,1,99),exe("cancel2",2450,2,"cancelled",1,1,None),
 dec("m2",2700,2,"hold","open quantity one",price=101),
 exe("x2",3500,2,"fill_out",1,0,102),
 row("rev","review",3601000,attempt=1,decision="p1",through_ms=T+3601000,status="observed",result_ref="demo:path1"),
 row("revC","review",3601100,"TEST-C",decision="c",through_ms=T+3600240,status="hypothetical",result_ref="demo:pathC")]
def check():
    with tempfile.TemporaryDirectory() as tmp:
        file=Path(tmp)/"test.sqlite"
        db=connect(file)
        for record in events:
            assert append(db,record)
        db.close()
        db=connect(file)
        for record in events:
            assert not append(db,record)
        bad=[]
        p=events[4]
        late=copy.deepcopy(p)
        late["attempt"]=5
        late["inputs"]["oi"]=events[9]["inputs"]["oi"]
        bad.extend([late,dict(p),dict(p,attempt=4,inputs={"oi":p["inputs"]["oi"]}),dict(p,attempt=5,plan=dict(p["plan"],stop=101)),dict(p,mode="real"),dict(p,result=3),
                    dict(p,symbol="OTHER"),dict(events[-1],through_ms=T+10),dict(events[6],attempt=2),
                    dict(events[6],qty=None),dict(events[6],decision="w",attempt=0),
                    dict(events[6],mode="shadow"),dict(events[3],mode="sim1")])
        shadow_db=connect(":memory:")
        shadow=[dict(x,mode="shadow") for x in events[:5]]
        for x in shadow: assert append(shadow_db,x)
        try: append(shadow_db,dict(events[6],mode="shadow"))
        except ValueError as err: assert "SIM1" in str(err)
        else: raise AssertionError("fake fill in shadow")
        shadow_db.close()
        for i,r in enumerate(bad+[dict(p,why="overwrite")]):
            if i<len(bad): r=dict(r,id="bad"+str(i))
            try: append(db,r)
            except ValueError as err:
                if i==0: assert "будущего" in str(err)
            else: raise AssertionError(i)
        out=[json.loads(x[0]) for x in db.execute("SELECT body FROM log ORDER BY seq")]
        assert out==events
        db.close()
        print(len(events),"events, replay unchanged,",len(bad)+1,"invalid records rejected")
if __name__=="__main__":
    check()
    Path("example.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in events),encoding="utf-8")

def check_audit():
    from session import audit
    def run(data):
        db=connect(":memory:")
        for r in data: append(db,r)
        a=audit(db,"demo-01","fixture",2)
        db.close()
        return set(a["flags"])
    assert run(events)=={"coverage_manual","review_missing","protection_gap_unverified"}
    assert {"attempt_gap","attempt_count_mismatch"}<=run([r for r in events if r["attempt"]!=1])
    assert "no_decision" in run([r for r in events if r["id"]!="b"])
    assert "stop_qty" in run([r for r in events if r["id"]!="sl2"])
    assert "position_open" in run([r for r in events if r["id"]!="x2"])
    assert "order_remainder" in run([r for r in events if r["id"]!="cancel2"])
    assert "protection_unverified" in run([r for r in events if r["id"]!="sl1"])
    assert "protection_unverified" in run([dict(r,price=98) if r["id"]=="sl2" else r for r in events])
    assert "protection_gap_unverified" not in run([dict(r,at_ms=r["at_ms"]-10) if r.get("event")=="stop_seen" else r for r in events])
    partial=events[:15]+[exe("part",2900,2,"fill_out",0.4,0.6,101),exe("last",3500,2,"fill_out",0.6,0,102)]+events[16:]
    assert "protection_unverified" in run(partial)
    partial.insert(16,exe("reset",2910,2,"stop_seen",0.6,0.6,99))
    assert "protection_unverified" not in run(partial)
    print("11 session checks passed")
if __name__=="__main__": check_audit()

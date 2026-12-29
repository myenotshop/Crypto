"""Independent narrow real RLIMIT_FSIZE test, only own child and loopback."""
import json, resource, sqlite3, subprocess, sys, tempfile, socketserver, threading
from pathlib import Path
import transport_authority1254 as T
import loopback_body1258 as V

BODY=b'{"serverTime":1798531590000}'
INTENT=V.Intent(8,"SYNUSDT","1m","time")

class Witness(T.Authority):
    def __init__(self,gate,mode):
        super().__init__(gate); self.mode=mode; self.calls=0; self.cause=None; self.returned=False; self.on_disk=None
    def run_synthetic(self,send,**kw):
        def observe():
            self.calls+=1
            outcome=send()
            self.returned=True
            if self.mode=="after":
                resource.setrlimit(resource.RLIMIT_FSIZE,(0,resource.getrlimit(resource.RLIMIT_FSIZE)[1]))
            return outcome
        try:
            out=super().run_synthetic(observe,**kw)
        except T.Denied as e:
            c=e.__cause__
            self.cause=[type(c).__name__,getattr(c,"sqlite_errorcode",None),getattr(c,"sqlite_errorname",None)] if c else None
            raise
        self.on_disk=state(self.directory)
        return out

def state(gate):
    with sqlite3.connect((Path(gate)/"gate.sqlite").as_uri()+"?mode=ro",uri=True) as db:
        return [*db.execute("select seq,kind,reason from events order by seq desc limit 1").fetchone(),db.execute("pragma integrity_check").fetchone()[0]]

def child(gate,port,mode):
    a=Witness(gate,mode); old=resource.getrlimit(resource.RLIMIT_FSIZE)
    if mode=="before": resource.setrlimit(resource.RLIMIT_FSIZE,(0,old[1]))
    try: r=V.acquire_fixture(a,INTENT,port,deadline_s=2)
    finally: resource.setrlimit(resource.RLIMIT_FSIZE,old)
    try: payload=V.for_current_guard(r.packet,INTENT)==BODY
    except ValueError: payload=False
    return dict(mode=mode,observed=r.observed_status,committed=r.outcome_committed,packet=bool(r.packet),payload=payload,reason=r.reason,
                callbacks=a.calls,callback_returned=a.returned,cause=a.cause,readback=a.on_disk)

def case(mode):
    gets=[]
    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            first=self.rfile.readline()
            while self.rfile.readline() not in (b"\r\n",b""): pass
            assert first==b"GET /fixture HTTP/1.1\r\n"
            gets.append(first)
            self.wfile.write(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "+str(len(BODY)).encode()+b"\r\nConnection: close\r\n\r\n"+BODY)
    with tempfile.TemporaryDirectory(prefix="real-fault1260-") as d,socketserver.TCPServer(("127.0.0.1",0),Handler) as srv:
        gate=T.provision_synthetic(Path(d)/"g")
        th=threading.Thread(target=srv.serve_forever,daemon=True); th.start()
        def run(m):
            return json.loads(subprocess.check_output([sys.executable,"-B",__file__,"child",str(gate),str(srv.server_address[1]),m],timeout=10))
        try:
            a=run(mode); n=len(gets); disk=state(gate); b=run("control")
            if mode=="after":
                assert n==1 and a["callbacks"]==1 and a["callback_returned"] and a["observed"]==200 and not a["packet"] and not a["committed"]
                assert a["cause"][2].startswith("SQLITE_IOERR"),a
                assert disk[1:]==["pending","before-dispatch","ok"] and b["callbacks"]==0 and not b["packet"] and len(gets)==1
                assert state(gate)[1:]==["unknown","lost-owner-pending","ok"]
            elif mode=="before":
                assert n==0 and a["callbacks"]==0 and not a["packet"] and not a["committed"] and disk[1:]==["ready","synthetic-provisioned","ok"]
                assert a["cause"][2].startswith("SQLITE_IOERR") and b["payload"] and len(gets)==1
            else:
                assert n==1 and a["payload"] and a["committed"] and a["readback"][1:]==["ready","http-200","ok"] and b["payload"] and len(gets)==2
            print(json.dumps(dict(mode=mode,A=a,B=b,afterA=disk,gets=len(gets)),sort_keys=True))
        finally: srv.shutdown(); th.join()
if __name__=="__main__":
    if len(sys.argv)>1: print(json.dumps(child(sys.argv[2],int(sys.argv[3]),sys.argv[4])))
    else:
        for _ in range(3):
            for mode in ("after","before","control"): case(mode)
        print("PASS 9/9 short DB; no partial-page/hot-journal claim")

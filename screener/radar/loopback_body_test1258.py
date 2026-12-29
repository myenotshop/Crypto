"""V tests — actual loopback, no external DNS/network/market. Output optional
synthetic packet bundle for the pinned graph guard VM. Not a market source.
"""
import base64, dataclasses, hashlib, json, socket, sqlite3, threading, time, tempfile
from pathlib import Path
import transport_authority1254 as T
import loopback_body1258 as V

def response(body, *, status=200, length=None, extra=b"", ctype=b"application/json"):
    if length is None: length=str(len(body)).encode()
    return (f"HTTP/1.1 {status} Fixture\r\n".encode()+b"Content-Type: "+ctype+b"\r\nContent-Length: "+length+b"\r\n"+extra+b"\r\n"+body)

class CommitFault(T.Authority):
    def _append(self,db,before,kind,duration,reason,db_id,lock_id):
        if before.kind=="pending" and kind=="ready":
            raise sqlite3.OperationalError("injected outcome failure")
        return super()._append(db,before,kind,duration,reason,db_id,lock_id)

def exercise(chunks, *, intent=None, cancel_after=False, cancel_before=False, commit_fail=False, invalid=False):
    intent=intent or V.Intent(7,"SYNUSDT","1m","klines")
    cancelled=threading.Event()
    if cancel_before: cancelled.set()
    hits=[]; errors=[]; stop=threading.Event()
    with tempfile.TemporaryDirectory(prefix="body1258-") as d, socket.socket() as s:
        s.bind(("127.0.0.1",0)); s.listen(); s.settimeout(.05)
        port=s.getsockname()[1]
        def serve():
            try:
                while not stop.is_set():
                    try: c,_=s.accept()
                    except TimeoutError: continue
                    with c:
                        c.settimeout(.5); r=b""
                        while b"\r\n\r\n" not in r:
                            part=c.recv(1024)
                            if not part: raise ValueError("request incomplete")
                            r+=part
                        hits.append(r)
                        if cancel_after: cancelled.set()
                        try:
                            for delay,chunk in chunks: 
                                if delay: time.sleep(delay)
                                if chunk: c.sendall(chunk)
                        except (BrokenPipeError,ConnectionResetError): pass
            except Exception as e: errors.append(repr(e))
        worker=threading.Thread(target=serve); worker.start()
        try:
            gate=T.provision_synthetic(Path(d)/"g")
            a=(CommitFault if commit_fail else T.Authority)(gate)
            start=time.monotonic()
            if invalid:
                try: V.acquire_fixture(a,intent,0)
                except ValueError: pass
                else: raise AssertionError("invalid accepted")
                result=None
            else:
                result=V.acquire_fixture(a,intent,port,deadline_s=.20,cancelled=cancelled.is_set)
            elapsed=time.monotonic()-start
            fresh=T.Authority(gate)
            kind=fresh.inspect().kind
            if kind in ('hold','pending','unknown'):
                later=V.acquire_fixture(fresh,intent,port,deadline_s=.20)
                assert later.packet is None and not later.outcome_committed,(kind,later)
            if commit_fail: assert fresh.inspect().kind=="unknown"
        finally:
            stop.set(); worker.join(2)
        assert not errors and not worker.is_alive(),errors
    assert all(x.startswith(b"GET /fixture HTTP/1.1\r\n") for x in hits)
    return result,kind,len(hits),elapsed

def check(name,chunks,kind,status,packet,committed=True,**options):
    r,k,h,elapsed=exercise(chunks,**options)
    assert h==(0 if options.get('cancel_before') or options.get('invalid') else 1),(name,h)
    assert k==kind,(name,k,r)
    if r:
        assert (r.observed_status,r.outcome_committed,r.packet is not None)==(status,committed,packet),(name,r)
    if name in ("slow-body","late-eof"): assert .17<=elapsed<.5,(name,elapsed)
    print(name,k,r.reason if r else 'preflight',h,round(elapsed*1000,1))
    return r

def single(raw): return [(0,raw)]

if __name__=="__main__":
    b=b'[["synthetic"]]'
    good=response(b)
    h=good[:-len(b)]
    r=check("split-valid",[(0,h+b[:2]),(.01,b[2:])],"ready",200,True)
    assert V.for_current_guard(r.packet,r.packet.intent)==b
    check("empty-body",single(response(b"")),"ready",200,False)
    check("bodyless-200",single(response(b"",length=b"10")),"unknown",200,False,False)
    check("short-body",single(response(b"[]",length=b"4")),"unknown",200,False,False)
    check("overrun-same",single(response(b"[]xx",length=b"2")),"unknown",200,False,False)
    check("overrun-late",[(0,response(b"[]")),(.01,b"x")],"unknown",200,False,False)
    check("duplicate-length",single(response(b"[]",extra=b"Content-Length: 2\r\n")),"unknown",200,False,False)
    check("missing-length",single(b"HTTP/1.1 200 X\r\nContent-Type: application/json\r\n\r\n[]"),"unknown",200,False,False)
    check("chunked-conflict",single(response(b"[]",extra=b"Transfer-Encoding: chunked\r\n")),"unknown",200,False,False)
    check("compress-unsupported",single(response(b"[]",extra=b"Content-Encoding: gzip\r\n")),"unknown",200,False,False)
    check("bad-media",single(response(b"[]",ctype=b"text/html")),"unknown",200,False,False)
    check("oversize",single(response(b"",length=str(V.MAX_BODY+1).encode())),"unknown",200,False,False)
    exact=b"[]"+b" "*(V.MAX_BODY-2)
    check("exact-body-cap",single(response(exact)),"ready",200,True)
    check("quoted-brackets",single(response(json.dumps(["["*200+chr(34)+chr(92)+"]"*200]).encode())),"ready",200,True)
    check("depth-at-cap",single(response(b"["*V.MAX_JSON_DEPTH+b"]"*V.MAX_JSON_DEPTH)),"ready",200,True)
    check("depth-over-cap",single(response(b"["*(V.MAX_JSON_DEPTH+1)+b"]"*(V.MAX_JSON_DEPTH+1))),"ready",200,False)
    check("slow-body",[(0,h),(.35,b)],"unknown",200,False,False)
    check("late-eof",[(0,good),(.35,b"")],"unknown",200,False,False)
    for name,payload in [("bad-json",b"[1"),("trailing-json",b"[]{}"),("bad-utf8",b'["\xff"]'),
                         ("nan",b"[NaN]"),("inf-exp",b"[1e999]"),("duplicate-json",b'{"a":1,"a":2}'),
                         ("too-deep",b"["*1500+b"]"*1500)]:
        check(name,single(response(payload)),"ready",200,False)
    check("503-hold-body-unread",single(response(b"",status=503,length=b"999",extra=b"Retry-After: 40\r\n")),"hold",503,False)
    check("429-unknown-body-unread",single(response(b"",status=429,length=b"999")),"unknown",429,False)
    check("redirect-no-follow",single(response(b"[]",status=302,extra=b"Location: /different\r\n")),"unknown",302,False)
    check("header-unknown",single(b"HTTP/1.1 200 X\r\nContent-Length:2"),"unknown",None,False,False)
    check("cancel-before",single(good),"ready",None,False,False,cancel_before=True)
    check("cancel-after",single(good),"ready",200,False,True,cancel_after=True)
    check("outcome-write-failure",single(good),"pending",200,False,False,commit_fail=True)
    check("invalid-static-input",single(good),"ready",None,False,False,invalid=True)
    # Ignore source label and hash forgery? No — source/intent/hash must match.
    for bad in (dataclasses.replace(r.packet,source="market"),dataclasses.replace(r.packet,body=b"[]"),
                dataclasses.replace(r.packet,intent=V.Intent(6,"SYNUSDT","1m","klines")),
                dataclasses.replace(r.packet,intent=V.Intent(7,"OTHERUSDT","1m","klines")),
                dataclasses.replace(r.packet,intent=V.Intent(7,"SYNUSDT","1m","time"))):
        try: V.for_current_guard(bad,r.packet.intent)
        except ValueError: pass
        else: raise AssertionError("stale/mutated packet admitted")
    print("PASS 33/33 actual response/preflight cases + 5/5 guard-handoff refusals")
    # New actual loopback bytes for the pinned existing market math (not classified by V).
    if len(__import__('sys').argv)>1:
        out={}; now=1798531560000+30000; step=60000; current=(now//step)*step
        times=V.Intent(8,"SYNUSDT","1m","time"); candles=V.Intent(8,"SYNUSDT","1m","klines")
        def build(key,obj,intent):
            raw=json.dumps(obj,separators=(",",":")).encode()
            result=check("graph-"+key,single(response(raw)),"ready",200,True,intent=intent)
            body=V.for_current_guard(result.packet,intent)
            out[key]={"source":result.packet.source,"intent":dataclasses.asdict(intent),"sha256":result.packet.sha256,"body64":base64.b64encode(body).decode()}
        rows=[[current-(7-i)*step,"100.00","105.00","99.00","102.00","1",current-(7-i)*step+step-1] for i in range(8)]
        build("time",{"serverTime":now},times); build("valid",rows,candles)
        build("gap",rows[:3]+rows[4:],candles)
        bad=json.loads(json.dumps(rows)); bad[-2][3]=True; build("badprice",bad,candles)
        build("stale",rows[:-2],candles)
        future=json.loads(json.dumps(rows)); future[-1][0]+=step; future[-1][6]+=step; build("futuregap",future,candles)
        build("too-few",rows[-3:],candles)
        Path(__import__('sys').argv[1]).write_text(json.dumps(out,indent=2))
        print("PASS 7/7 actual synthetic graph-input packets; semantic guard still required")

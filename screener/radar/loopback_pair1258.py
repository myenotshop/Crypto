"""Same T authority for two explicit synthetic fixture intents; separate data and
transport gate. No market/production graph, no automatic retry or service.
"""
from pathlib import Path
import json,socket,threading,tempfile,sqlite3
import transport_authority1254 as T
import loopback_body1258 as V
from loopback_body_test1258 import response

def case(mode):
    with tempfile.TemporaryDirectory(prefix="pair1258-") as tmp,socket.socket() as listener:
        g=T.provision_synthetic(Path(tmp)/"gate")
        a=T.Authority(g)
        listener.bind(("127.0.0.1",0)); listener.listen(); listener.settimeout(.05)
        port=listener.getsockname()[1]; hits=[]; errors=[]; stop=threading.Event()
        time_data=response(b'{"serverTime":1800000030000}')
        kline_data=response(b'[[1799999940000,"100","105","99","102","1",1799999999999]]')
        first={"normal":time_data,"hold":response(b"",status=503,extra=b"Retry-After: 40\r\n"),
               "unknown":response(b"",status=200,length=b"20"),"bad-json":response(b"{"),
               "generation":time_data}[mode]
        def serve():
            try:
                while not stop.is_set():
                    try:c,_=listener.accept()
                    except TimeoutError:continue
                    with c:
                        c.settimeout(.3);data=b""
                        while b"\r\n\r\n" not in data:
                            part=c.recv(1024)
                            if not part:raise ValueError("request ended")
                            data+=part
                        hits.append(data)
                        c.sendall(first if len(hits)==1 else kline_data)
            except Exception as e:errors.append(repr(e))
        t=threading.Thread(target=serve);t.start()
        try:
            i1=V.Intent(9,"SYNUSDT","1m","time")
            i2=V.Intent(9,"SYNUSDT","1m","klines")
            one=V.acquire_fixture(a,i1,port)
            if mode=="normal":
                assert one.packet and V.for_current_guard(one.packet,i1)==b'{"serverTime":1800000030000}'
                two=V.acquire_fixture(a,i2,port)
                assert two.packet and V.for_current_guard(two.packet,i2).startswith(b"[[")
                assert len(hits)==2 and a.inspect().kind=="ready"
            elif mode in ('hold','unknown'):
                assert one.packet is None
                two=V.acquire_fixture(a,i2,port)
                assert not two.outcome_committed and two.packet is None and len(hits)==1
                assert a.inspect().kind==mode
            elif mode=="bad-json":
                assert one.packet is None and one.outcome_committed and len(hits)==1
                assert a.inspect().kind=="ready" # known transport, no data, caller does not retry
            else:
                assert one.packet and len(hits)==1
                changed=V.Intent(10,"OTHERUSDT","1m","time")
                try:V.for_current_guard(one.packet,changed)
                except ValueError:pass
                else:raise AssertionError("stale generation")
            with sqlite3.connect(g/"gate.sqlite") as db:
                kinds=[x[0] for x in db.execute("SELECT kind FROM events ORDER BY seq")]
            if mode=="normal":assert kinds==["ready","pending","ready","pending","ready"]
            else:assert len(kinds)==3
            print(mode,len(hits),",".join(kinds))
        finally:stop.set();t.join(2)
        assert not errors and not t.is_alive(),errors
if __name__=="__main__":
    for m in ("normal","hold","unknown","bad-json","generation"):case(m)
    print("PASS 5/5 same-authority synthetic time/klines sequence cases")

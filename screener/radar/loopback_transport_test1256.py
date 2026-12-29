"""Actual loopback fixtures. No remote host, no credentials, no market data."""
import socket, threading, time, tempfile
from pathlib import Path
import transport_authority1254 as T
from loopback_transport1256 import observe_fixture

def response(status, headers=b""):
    return b"HTTP/1.1 "+str(status).encode()+b" Fixture\r\n"+headers+b"\r\n"
cases=[
("normal",response(200), "ready",0,False),
("no-retry-after-503",response(503),"hold",20000,False),
("visible-ra-504",response(504,b"Retry-After: 40\r\n"),"hold",40000,False),
("duplicate-ra",response(503,b"Retry-After: 1\r\nRetry-After: 60\r\n"),"unknown",0,False),
("missing-ra-429",response(429),"unknown",0,False),
("429-floor",response(429,b"Retry-After: 2\r\n"),"hold",120000,False),
("451",response(451),"unknown",0,False),
("redirect",response(302,b"Location: /against-policy\r\n"),"unknown",0,False),
("interim",response(100)+response(200),"unknown",0,False),
("malformed",b"HTTP/1.1 503 Fixture\r\n Retry-After: 40\r\n\r\n","unknown",0,False),
("truncated",b"HTTP/1.1 503 Fixture\r\nRetry-After: 40","unknown",0,False),
("oversize",response(200,b"X-Foo: "+b"x"*17000+b"\r\n"),"unknown",0,False),
("slow-drip",response(200,b"X-Long: "+b"x"*20+b"\r\n"),"unknown",0,True),
]
def check(name,payload,kind,duration,drip):
    hits=[]; errors=[]
    with socket.socket() as listener, tempfile.TemporaryDirectory(prefix="http1256-") as d:
        listener.bind(("127.0.0.1",0)); listener.listen(); listener.settimeout(.45)
        port=listener.getsockname()[1]
        def serve():
            try:
                while True:
                    try: conn,_=listener.accept()
                    except TimeoutError: return
                    with conn:
                        conn.settimeout(.5)
                        data=b""
                        while b"\r\n\r\n" not in data:
                            x=conn.recv(1024)
                            if not x: break
                            data+=x
                        hits.append(data)
                        try:
                            if drip:
                                for ch in payload:
                                    conn.sendall(bytes([ch])); time.sleep(.025)
                            else: conn.sendall(payload)
                        except (BrokenPipeError,ConnectionResetError): pass
            except Exception as e: errors.append(repr(e))
        worker=threading.Thread(target=serve); worker.start()
        try:
            a=T.Authority(T.provision_synthetic(Path(d)/'gate'))
            entry=time.monotonic()
            try: a.run_synthetic(lambda:observe_fixture(port,deadline_s=.22))
            except T.Denied: pass
            elapsed=time.monotonic()-entry
            s=a.inspect()
            assert (s.kind,s.duration_ms)==(kind,duration),(name,s)
            if kind!="ready":
                try:
                    a.run_synthetic(lambda:observe_fixture(port,deadline_s=.22))
                    raise AssertionError("unexpected repeat")
                except T.Denied: pass
            if drip: assert .17<=elapsed<.45,elapsed
            print(name,s.kind,s.duration_ms,round(elapsed*1000,1))
        finally:
            worker.join(3)
        assert not worker.is_alive() and not errors and len(hits)==1,(hits,errors)
        assert hits[0].startswith(b"GET /fixture HTTP/1.1\r\n"),hits
if __name__=="__main__":
    for case in cases: check(*case)
    print("PASS 13/13 actual loopback; exactly one request in each case")

"""Exact U/T date QA acceptance + new full expiry boundary; synthetic loopback."""
import datetime as dt
from email.utils import format_datetime
from pathlib import Path
import socket, tempfile, threading
import transport_authority1254 as T
import loopback_transport1256 as U

BASE=dt.datetime(2040,2,29,23,59,30,tzinfo=dt.timezone.utc)
def date(n): return format_datetime(BASE+dt.timedelta(seconds=n),usegmt=True)
def raw(code, headers):
    return (f"HTTP/1.1 {code} Fixture\r\n"+"".join(x+"\r\n" for x in headers)+"\r\n").encode()
def deny(f,expected):
    try: f()
    except T.Denied as e:
        assert e.reason.startswith(expected),e.reason
        return e
    raise AssertionError("unexpected dispatch")
def case(code,headers,kind,duration):
    replies=[raw(code,headers),raw(200,[])]
    hits=[]; errors=[]; stop=threading.Event()
    with tempfile.TemporaryDirectory(prefix='date1258-') as tmp, socket.socket() as s:
        s.bind(('127.0.0.1',0)); s.listen(); s.settimeout(.05)
        port=s.getsockname()[1]
        def serve():
            try:
                while not stop.is_set():
                    try: c,_=s.accept()
                    except TimeoutError: continue
                    with c:
                        c.settimeout(.3); request=b""
                        while b"\r\n\r\n" not in request:
                            part=c.recv(1024)
                            if not part: raise ValueError("truncated")
                            request+=part
                        hits.append(request)
                        c.sendall(replies[len(hits)-1])
            except Exception as e: errors.append(repr(e))
        thread=threading.Thread(target=serve); thread.start()
        try:
            g=T.provision_synthetic(Path(tmp)/'g')
            m=[100.0]
            a=T.Authority(g,mono=lambda:m[0])
            send=lambda:U.observe_fixture(port)
            assert a.run_synthetic(send).status==code
            assert (a.inspect().kind,a.inspect().duration_ms)==(kind,duration)
            fresh=T.Authority(g,mono=lambda:m[0])
            deny(lambda:fresh.run_synthetic(send),kind)
            assert len(hits)==1
            if kind=='hold':
                m[0]+=duration/1000-.1
                assert deny(lambda:a.run_synthetic(send),'hold').remaining_ms>0
                assert len(hits)==1
                m[0]+=0.11
                assert a.run_synthetic(send).status==200
                assert a.inspect().kind=='ready' and len(hits)==2
            else:
                m[0]+=100000
                deny(lambda:a.run_synthetic(send),'unknown'); assert len(hits)==1
        finally:
            stop.set(); thread.join(2)
        assert not errors and not thread.is_alive(),errors
    print(code,kind,duration,'GET',len(hits),'expiry checked' if kind=='hold' else 'sticky')
if __name__=='__main__':
    for code,floor in [(503,20000),(429,120000)]:
        for headers,kind,duration in [
            (['Date: '+date(0),'Retry-After: '+date(40)],'hold',max(40000,floor)),
            (['Date: '+date(39),'Date: '+date(0),'Retry-After: '+date(40)],'unknown',0),
            (['Retry-After: '+date(40)],'unknown',0),
            (['Date: '+date(0),'Retry-After: '+date(-40)],'hold',floor)]:
            case(code,headers,kind,duration)
    case(429,['Date: '+date(0),'Retry-After: '+date(200)],'hold',200000)
    print('PASS 9/9 real loopback + exact modeled hold expiry; no real 40s wait')

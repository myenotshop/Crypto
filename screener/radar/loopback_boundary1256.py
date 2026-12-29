"""Separate, post-ASK header bound and data-plane boundary checks; no network external."""
import socket, threading
from loopback_transport1256 import observe_fixture, MAX_HEADER

def observe(raw):
    with socket.socket() as s:
        s.bind(("127.0.0.1",0)); s.listen(); s.settimeout(1)
        hits=[]
        def serve():
            c,_=s.accept()
            with c:
                c.settimeout(1)
                got=b""
                while b"\r\n\r\n" not in got:
                    chunk=c.recv(1024)
                    if not chunk: raise AssertionError("client closed")
                    got+=chunk
                hits.append(got)
                c.sendall(raw)
        t=threading.Thread(target=serve); t.start()
        try:
            try: outcome=observe_fixture(s.getsockname()[1],deadline_s=.5)
            except ValueError: outcome=None
        finally: t.join(2)
        assert not t.is_alive() and len(hits)==1
        return outcome
prefix=b"HTTP/1.1 200 OK\r\nX-Size: "
suffix=b"\r\n\r\n"
for n in (MAX_HEADER-1,MAX_HEADER,MAX_HEADER+1):
    raw=prefix+b"x"*(n-len(prefix)-len(suffix))+suffix
    res=observe(raw)
    assert (res is not None)==(n<=MAX_HEADER)
    print("header bytes",n,"accepted",res is not None)
bodyless=observe(b"HTTP/1.1 200 OK\r\nContent-Length: 1000\r\n\r\n")
assert bodyless.status==200 and bodyless.headers_complete
print("LIMITATION 200 header observed with promised empty body; not data-plane success")
print("PASS 4/4 boundary assertions")

"""U experimental loopback-only HTTP header observation for T, no market data.
One socket, one fixed GET, no DNS/proxy/redirect/retry/TLS/body consumption.
The monotonic deadline covers connect, send and complete header read.
Only trusted fixtures on 127.0.0.1; never a production/client transport.
"""
import math
import re
import socket
import time
from transport_authority1254 import Observation

_HEADER = re.compile(rb"[!#$%&'*+.^_`|~0-9a-zA-Z-]+")
_STATUS = re.compile(rb"HTTP/1\.[01] ([1-5][0-9][0-9])(?: [\x20-\x7e]*)?")
_REQUEST = b"GET /fixture HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
MAX_HEADER = 16384

def parse_header(raw):
    if not raw.endswith(b"\r\n\r\n") or len(raw)>MAX_HEADER:
        raise ValueError("incomplete-or-large-header")
    lines=raw[:-4].split(b"\r\n")
    m=_STATUS.fullmatch(lines[0])
    if not m: raise ValueError("malformed-status")
    headers={}
    for line in lines[1:]:
        name, sep, val=line.partition(b":")
        if not sep or not _HEADER.fullmatch(name) or any(c<32 and c!=9 or c>=127 for c in val):
            raise ValueError("malformed-header")
        headers.setdefault(name.lower(), []).append(val.strip(b" \t").decode("ascii"))
    def single(name, duplicate):
        vals=headers.get(name, [])
        return vals[0] if len(vals)==1 else duplicate if vals else None
    # Duplicate Retry-After is ambiguous, not missing; T treats empty as invalid.
    return Observation(int(m.group(1)), single(b"retry-after",""), single(b"date",None), True)

def observe_fixture(port, *, deadline_s=.3):
    if type(port) is not int or not 1<=port<=65535: raise ValueError("port")
    if (type(deadline_s) not in (int,float) or not math.isfinite(deadline_s)
            or not 0<deadline_s<=5): raise ValueError("deadline")
    end=time.monotonic()+deadline_s
    def remaining():
        left=end-time.monotonic()
        if left<=0: raise TimeoutError("absolute-header-deadline")
        return left
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
        s.settimeout(remaining()); s.connect(("127.0.0.1", port))
        s.settimeout(remaining()); s.sendall(_REQUEST)
        buf=bytearray()
        while True:
            remaining()
            ix=buf.find(b"\r\n\r\n")
            if ix>=0:
                result=parse_header(bytes(buf[:ix+4]))
                remaining()
                return result
            if len(buf)>=MAX_HEADER: raise ValueError("oversize-header")
            s.settimeout(remaining())
            part=s.recv(min(2048,MAX_HEADER-len(buf)))
            if not part: raise ValueError("truncated-header")
            buf.extend(part)

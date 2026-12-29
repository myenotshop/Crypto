"""V — bounded synthetic loopback body capture + immutable guard handoff.

T/U remain unchanged. No remote hosts/market, no service, proxy, TLS, automatic
retry, chunking, compression or data-plane trading permission. HTTP status and
payload validity are separate. Only complete, framed, strict JSON is an input
to the existing graph guard, never a market snapshot or learning evidence.
"""
from __future__ import annotations
import dataclasses
import hashlib
import json
import math
import re
import socket
import time
import transport_authority1254 as T
import loopback_transport1256 as U

MAX_BODY = 262144
MAX_JSON_DEPTH = 64
SOURCE = "synthetic_loopback"
@dataclasses.dataclass(frozen=True)
class Intent:
    generation: int
    symbol: str
    interval: str
    endpoint: str
    def __post_init__(self):
        if (type(self.generation) is not int or not 0 <= self.generation < 2**53
                or not isinstance(self.symbol,str) or not re.fullmatch(r"[A-Z0-9]{1,24}USDT",self.symbol)
                or type(self.interval) is not str or self.interval != "1m"
                or type(self.endpoint) is not str or self.endpoint not in ("time","klines")):
            raise ValueError("invalid-fixture-intent")

@dataclasses.dataclass(frozen=True)
class Packet:
    intent: Intent
    body: bytes
    sha256: str
    source: str = SOURCE

@dataclasses.dataclass(frozen=True)
class RejectedBody:
    # Identity reported by bounded capture; never forwarded to graph math.
    sha256: str
    bytes: int

@dataclasses.dataclass(frozen=True)
class Attempt:
    observed_status: int | None
    outcome_committed: bool
    packet: Packet | None
    reason: str
    rejection: RejectedBody | None = None
    blocked: str | None = None

class BodyFault(RuntimeError):
    def __init__(self, observation, reason):
        super().__init__(reason)
        self.observation = observation
        self.reason=reason

def _fields(raw):
    # U.parse_header has already rejected malformed field names/values/folding.
    fields={}
    for line in raw[:-4].split(b"\r\n")[1:]:
        k,v=line.split(b":",1)
        fields.setdefault(k.lower(), []).append(v.strip(b" \t"))
    return fields

def _framing(raw, obs):
    fields = _fields(raw)
    if b"transfer-encoding" in fields:
        raise BodyFault(obs,"transfer-encoding-unsupported")
    if [x.lower() for x in fields.get(b"content-encoding", [b"identity"])] != [b"identity"]:
        raise BodyFault(obs,"content-encoding-unsupported")
    media=fields.get(b"content-type",[])
    if len(media)!=1 or media[0].lower() not in (b"application/json",b"application/json; charset=utf-8"):
        raise BodyFault(obs,"content-type-unsupported")
    lengths=fields.get(b"content-length",[])
    if len(lengths)!=1 or not re.fullmatch(rb"0|[1-9][0-9]{0,8}",lengths[0]):
        raise BodyFault(obs,"content-length-ambiguous")
    size=int(lengths[0])
    if size>MAX_BODY: raise BodyFault(obs,"body-too-large")
    return size

def _strict_json(body):
    # Do not depend on the host interpreter recursion limit. Bound nesting
    # before parsing; brackets in escaped/quoted string contents are not syntax.
    depth=0; quoted=False; escaped=False
    for b in body:
        if quoted:
            if escaped: escaped=False
            elif b==92: escaped=True
            elif b==34: quoted=False
        elif b==34: quoted=True
        elif b in (91,123):
            depth+=1
            if depth>MAX_JSON_DEPTH: raise ValueError("json-depth")
        elif b in (93,125):
            depth-=1
            if depth<0: raise ValueError("json-depth")
    if quoted or depth: raise ValueError("json-depth")
    def object_hook(pairs):
        obj={}
        for k,v in pairs:
            if k in obj: raise ValueError("duplicate-json-key")
            obj[k]=v
        return obj
    def reject(_): raise ValueError("nonfinite-json")
    def finite(x):
        f=float(x)
        if not math.isfinite(f): raise ValueError("nonfinite-json")
        return f
    json.loads(body.decode("utf-8","strict"),object_pairs_hook=object_hook,
               parse_constant=reject,parse_float=finite)

def _preflight(port, deadline_s):
    if type(port) is not int or not 1<=port<=65535: raise ValueError("port")
    if type(deadline_s) not in (int,float) or not math.isfinite(deadline_s) or not 0<deadline_s<=5:
        raise ValueError("deadline")

def _bound_request(intent):
    """Only a closed synthetic route set; never caller URL/headers/host.

    A request target proves what was asked for, not the identity or truth of
    the returned candles. The time request is global; klines names the symbol.
    """
    if not isinstance(intent,Intent) or intent.symbol not in ("SYNUSDT","ALTUSDT"):
        raise ValueError("unsupported-bound-fixture-intent")
    if intent.endpoint=="time":
        target=b"/fixture/time"
    elif intent.endpoint=="klines":
        target=(f"/fixture/klines?symbol={intent.symbol}&interval=1m&limit=151").encode("ascii")
    else:
        raise ValueError("unsupported-bound-fixture-endpoint")
    return b"GET "+target+b" HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"

def capture(port, *, deadline_s=.5, bound_intent=None):
    """Return observation, complete raw body or None. The deadline includes EOF.
    Non-200: preserve exact U header observation; body intentionally ignored.
    200 with unknown framing/read error: raise BodyFault, T stays sticky unknown.
    """
    _preflight(port,deadline_s)
    request=U._REQUEST if bound_intent is None else _bound_request(bound_intent)
    deadline=time.monotonic()+deadline_s
    def left():
        n=deadline-time.monotonic()
        if n<=0: raise TimeoutError("absolute-response-deadline")
        return n
    obs=None
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
            s.settimeout(left()); s.connect(("127.0.0.1",port))
            s.settimeout(left()); s.sendall(request)
            buf=bytearray()
            while True:
                left()
                ix=buf.find(b"\r\n\r\n")
                if ix>=0:
                    raw=bytes(buf[:ix+4]); body=bytearray(buf[ix+4:])
                    obs=U.parse_header(raw); left()
                    break
                if len(buf)>=U.MAX_HEADER: raise ValueError("oversize-header")
                s.settimeout(left())
                b=s.recv(min(2048,U.MAX_HEADER-len(buf)))
                if not b: raise ValueError("truncated-header")
                buf.extend(b)
            if obs.status!=200: return obs,None
            size=_framing(raw,obs)
            if len(body)>size: raise BodyFault(obs,"body-overrun")
            while len(body)<size:
                s.settimeout(left()); b=s.recv(min(8192,size-len(body)))
                if not b: raise BodyFault(obs,"body-truncated")
                body.extend(b)
            # Close contract: exactly one response, no trailing data / second
            # response. Refuse even a server which holds open past the deadline.
            s.settimeout(left())
            if s.recv(1): raise BodyFault(obs,"body-overrun")
            left()
            return obs,bytes(body)
    except (OSError,TimeoutError) as e:
        if obs is not None and obs.status==200:
            raise BodyFault(obs,"body-timeout-or-io") from e
        raise

def acquire_fixture(authority, intent, port, *, deadline_s=.5, cancelled=lambda:False, bound_route=False):
    """One explicit synthetic attempt. Never returns a packet before outcome commit.
    If status/framing not trustworthy, T denies after opaque transport. Fully
    received but bad JSON is known HTTP 200 + no data, not automatic retry.
    """
    if not isinstance(authority,T.Authority) or not isinstance(intent,Intent):
        raise ValueError("invalid-fixture-authority-or-intent")
    _preflight(port,deadline_s)
    if type(bound_route) is not bool: raise ValueError("bound-route-mode")
    if bound_route: _bound_request(intent) # before authority claim or socket
    observed=None; candidate=None; rejection=None; issue="not-dispatched"; entered=False
    def callback():
        nonlocal observed,candidate,rejection,issue,entered
        entered=True
        try:
            observed,body=capture(port,deadline_s=deadline_s,bound_intent=intent if bound_route else None)
        except BodyFault as e:
            observed=e.observation; issue=e.reason
            raise
        except (ValueError,OSError,TimeoutError):
            issue="unknown-headers-or-io"; raise
        if observed.status!=200:
            issue="non-200-header-only"
        else:
            try: _strict_json(body)
            except (ValueError, UnicodeError, RecursionError):
                issue="invalid-json"
                rejection=RejectedBody(hashlib.sha256(body).hexdigest(),len(body))
            else:
                candidate=Packet(intent,body,hashlib.sha256(body).hexdigest())
                issue="synthetic-json-for-existing-guard"
        return observed
    try:
        authority.run_synthetic(callback,cancelled=cancelled)
    except T.Denied as e:
        # Only this read, only before entering the one callback that can
        # open the socket. Prior pending/unknown delivery remains unknown.
        # Other denials and interrupted IPC do not produce this proof.
        blocked=None
        if not entered:
            if e.reason=="hold": blocked="hold"
            elif re.fullmatch(r"unknown:[a-z0-9-]{1,100}",e.reason): blocked="unknown"
        return Attempt(observed.status if observed else None,False,None,
                       e.reason+":"+issue,blocked=blocked)
    if cancelled():
        return Attempt(observed.status,True,None,"cancelled-after-dispatch")
    return Attempt(observed.status,True,candidate,issue,rejection)

def for_current_guard(packet, current_intent):
    """Only a verified synthetic input to existing math. Not market freshness.
    Request context equality guards stale generation/symbol/endpoint. Digest is
    integrity, not authentication, and this is not a persistent replay ledger.
    """
    if (not isinstance(packet,Packet) or not isinstance(current_intent,Intent)
            or packet.source!=SOURCE or packet.intent!=current_intent
            or type(packet.body) is not bytes or len(packet.body)>MAX_BODY
            or hashlib.sha256(packet.body).hexdigest()!=packet.sha256):
        raise ValueError("guard-handoff-refused")
    _strict_json(packet.body)
    return packet.body

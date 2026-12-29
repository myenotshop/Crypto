"""W: trusted persistent synthetic-only subprocess; one bounded request per GET.
No provisioning, no market transport, no auto retry or dynamic endpoint URL.
"""
import base64
import dataclasses
import json
import sys
from pathlib import Path
import loopback_body1258 as V
import transport_authority1254 as T

MAX_REQUEST=512
FIELDS={"seq","generation","symbol","interval","endpoint"}
def main():
    if len(sys.argv) not in (3,4) or (len(sys.argv)==4 and sys.argv[3]!="bound"): return 2
    bound_route=len(sys.argv)==4
    # Owner supplies an isolated existing gate directory and fixed loopback port.
    gate=Path(sys.argv[1]).absolute()
    port=int(sys.argv[2]); V._preflight(port,2)
    authority=T.Authority(gate)
    seq=0
    while True:
        raw=sys.stdin.buffer.readline(MAX_REQUEST+1)
        if not raw: return 0
        if len(raw)>MAX_REQUEST or not raw.endswith(b"\n"): return 2
        try:
            V._strict_json(raw)
            req=json.loads(raw)
            if type(req) is not dict or set(req)!=FIELDS or type(req["seq"]) is not int or req["seq"]!=seq+1 or req["seq"]>=2**53:
                return 2
            seq=req.pop("seq")
            intent=V.Intent(**req)
        except (ValueError,TypeError,UnicodeError,RecursionError): return 2
        try:
            result=V.acquire_fixture(authority,intent,port,deadline_s=2,bound_route=bound_route)
        except ValueError:
            return 2  # fail closed before socket for unsupported bound intent
        packet=None
        if result.outcome_committed and result.observed_status==200 and result.packet:
            raw=V.for_current_guard(result.packet,intent)
            packet={"source":result.packet.source,"sha256":result.packet.sha256,
                    "body64":base64.b64encode(raw).decode("ascii")}
        frame={"seq":seq,"intent":dataclasses.asdict(intent),"outcome_committed":result.outcome_committed,
               "observed_status":result.observed_status,"reason":result.reason,"packet":packet,
               "rejection":dataclasses.asdict(result.rejection) if result.rejection else None,
               "blocked":result.blocked}
        print(json.dumps(frame,separators=(",",":"),ensure_ascii=True),flush=True)
if __name__=="__main__":
    sys.exit(main())

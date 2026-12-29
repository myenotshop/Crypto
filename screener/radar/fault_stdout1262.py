"""Own test-only stdout observer. Runs exact W worker; real SIGKILL during
write call AFTER read-only journal witness. No changes to W, no fake Node error.
"""
import json, os, runpy, signal, sqlite3, sys
from pathlib import Path
script,gate,port=sys.argv[1:]
mode=os.environ["ENOT_TEST_MODE"]; mark=Path(os.environ["ENOT_TEST_MARK"])
real=sys.stdout
class Witness:
    def write(self,s):
        if s.startswith("{") and not mark.exists():
            with sqlite3.connect((Path(gate)/"gate.sqlite").as_uri()+"?mode=ro",uri=True) as db:
                rows=db.execute("select seq,kind,reason,digest from events order by seq").fetchall()
            assert rows[-1][1:3]==("ready","http-200") and rows[-1][0]==2
            mark.write_text(json.dumps({"rows":rows,"planned_bytes":len(s.encode()),"mode":mode}))
            if mode=="partial": real.write(s[:len(s)//2]); real.flush()
            if mode in ("zero","partial"): os.kill(os.getpid(),signal.SIGKILL)
        return real.write(s)
    def flush(self): return real.flush()
sys.stdout=Witness()
sys.argv=[script,gate,port]
runpy.run_path(script,run_name="__main__")

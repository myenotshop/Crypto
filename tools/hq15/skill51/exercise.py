"""Pipe one bar at a time. Log the exact first answers before asking for the key."""
from pathlib import Path
import json,subprocess,sys,hashlib
from baseline import data
root=Path(__file__).resolve().parent
def run(seq):
    answers=[]
    with subprocess.Popen([sys.executable,'-I','-B',str(root/'stream51.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as child:
        for t,bar in enumerate(seq,1):
            print(json.dumps(bar),file=child.stdin,flush=True)
            a=json.loads(child.stdout.readline())
            for field in ['close1_at','close3_at']:
                if answers and answers[-1][field] is not None:assert a[field]==answers[-1][field]
                elif a[field] is not None:assert a[field]==t
            answers.append(a)
        child.stdin.close()
        assert child.wait()==0
    return answers
if __name__=='__main__':
    traces={name:run(series) for name,series in data.items()}
    for name,obj in [('trace.json',traces),('ответы.json',{n:t[-1] for n,t in traces.items()})]:
        value=(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n').encode()
        path=root/name
        if path.exists():assert path.read_bytes()==value
        else:path.write_bytes(value)
        print(name,hashlib.sha256(value).hexdigest())

"""Run the pinned previous learner on successively released bars, without levels."""
import json,sys,hashlib,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
raw=(root/'входы.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='8a04114a79896358f705520d81b36e7295868cfca22f6810376de6f504d4149c'
data=json.loads(raw)
def feed(bars):
    rows=[]
    for i,(o,h,l,c) in enumerate(bars,1):
        rows.append(dict(stream='SIM/M1',end=i,received=i,final=True,o=o,h=h,l=l,c=c))
        yield json.dumps(dict(t=i,rows=rows))
if __name__=='__main__':
    out={}
    for name,series in data.items():
        proc=subprocess.run([sys.executable,'-I','-B',str(root.parent/'skill49/practice49.py')],input='\n'.join(feed(series))+'\n',text=True,capture_output=True,check=True)
        ans=[json.loads(x) for x in proc.stdout.splitlines()]
        assert len(ans)==len(series)
        out[name]=[[i,a] for i,a in enumerate(ans,1) if i==1 or a!=ans[i-2]]
    print(json.dumps(out,ensure_ascii=False,indent=2))

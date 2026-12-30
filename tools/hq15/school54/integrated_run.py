"""Send one visible prefix per fresh process. No IDs, file references, labels or total length."""
from pathlib import Path
import json,subprocess,sys,hashlib
here=Path(__file__).resolve().parent

def packet(bars,t):
    rows=[dict(stream='SIM/M1',end=i,received=i,final=True,**dict(zip('ohlc',bar)))
          for i,bar in enumerate(bars[:t],1)]
    return (json.dumps(dict(rows=rows,t=t),sort_keys=True)+'\n').encode()

def run(bars,reader):
    output=[]
    for t in range(1,len(bars)+1):
        inp=packet(bars,t)
        assert inp==packet(bars[:t]+[[9,10,7,8]],t)
        proc=subprocess.run([sys.executable,'-I','-B',str(reader)],input=inp,cwd=reader.parent,
            capture_output=True,check=True,timeout=10)
        row=json.loads(proc.stdout)
        out={k:row.get(k) for k in ('trend','events','point','line','state','reason','trade')}
        output.append(out)
    return output

if __name__=='__main__':
    integrated.json.loads((here/'charts.json').read_bytes())
    assert set(charts)==set('AB')
    reader=here/'joined.py'
    print(json.dumps({k:run(b,reader) for k,b in charts.items()},sort_keys=True))

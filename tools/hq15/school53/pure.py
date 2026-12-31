from pathlib import Path
import sys,subprocess,json
h=Path(__file__).resolve().parent
data=json.loads((h/'pure.json').read_bytes())
assert set(data)==set('PQR')
answers={}
for k,bars in data.items():
    assert all(len(b)==4 for b in bars)
    rows=[dict(stream='SIM/M1',end=i,received=i,final=True,**dict(zip('ohlc',b))) for i,b in enumerate(bars,1)]
    inp=''.join(json.dumps(dict(rows=rows[:i],t=i))+'\n' for i in range(1,len(rows)+1))
    v=subprocess.run([sys.executable,'-I','-B',str(h/'sequence.py')],input=inp,text=True,
                     check=True,capture_output=True)
    answers[k]=[json.loads(r) for r in v.stdout.splitlines()]
    assert len(answers[k])==len(rows)
print(json.dumps(answers,sort_keys=True))

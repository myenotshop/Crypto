from pathlib import Path
import json,hashlib,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import read,root
from run import packet
from joined import joined
def verify():
    assert hashlib.sha256((root/'integrated_key.json').read_bytes()).hexdigest()==(root/'integrated.sha256').read_text().split()[0]
    charts,answers,key=map(read,['integrated.json','integrated_first.json','integrated_key.json'])
    assert set(charts)==set(answers)==set(key)==set('AB')
    for k,ref in key.items():
        bars=charts[k]
        steps=answers[k]
        assert len(steps)==len(bars)
        for i,r in enumerate(steps,1):
            events=[e for e in ref['events'] if e[1]<=i]
            assert r['events']==events and not r['trade']
            if events and events[-1][0]=='BOS':assert r['trend'] is None
            prediction=joined(**json.loads(packet(bars,i)))
            assert {a:prediction.get(a) for a in r}==r
        assert all(r[f]==ref[f] for f in ref)
    print('2/2:',sum(map(len,charts.values())),'prefixes')
if __name__=='__main__':verify()

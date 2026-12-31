from pathlib import Path
import json,sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import read,root
from run import packet
from joined import joined
from reverse import reverse
def audit():
    assert hashlib.sha256((root/'reverse_key.json').read_bytes()).hexdigest()==(root/'reverse.sha256').read_text().split()[0]
    cases=read('reverse_input.json')
    key=read('reverse_key.json')
    first=read('reverse_first.json')
    assert set(cases)==set(key)==set(first)==set('XYZ')
    for k,(side,old,seq) in cases.items():
        goal=key[k]
        assert len(first[k])==len(seq)
        for i,r in enumerate(first[k],1):
            assert not r['trade'] and reverse(side,old,seq[:i])==r
            if goal['at'] is None or i<goal['at']:assert r['line']==old and r['point'] is None and r['at'] is None
        assert all(r[f]==goal[f] for f in goal)
    print('after BOS: 3/3, prefixes',sum(map(len,first.values())))
    for k,b in read('charts.json').items():
        for i in range(1,len(b)+1):
            data=json.loads(packet(b,i))
            result=joined(**data)
            assert result==joined(json.loads(packet(b+[[1,2,1,2]],len(b)+1))['rows'],i)
            assert result['events']==[ev for ev in read('key.json')[k]['events'] if ev[1]<=i]
    print('all prefixes stable including after BOS')
    print(result)
if __name__=='__main__':audit()

"""Regression and invariance after disclosure. Not new independent examples."""
import json,hashlib
from exercise import root, run, data
from stream51 import Reader
from pathlib import Path
import subprocess,sys
D=hashlib.sha256
sha='89c13399c5f5bc1e4bc321149da1218ac19419cbaf8818804c02f1263e1a1f9c'
assert D((root/'stream51.py').read_bytes()).hexdigest()=='14b15e03146de07d5208ae253252b22baaf74ac05418a6cad92b343074da490d'
assert D((root/'trace.json').read_bytes()).hexdigest()=='043804a9afb2b0592f38b086624be6b4d3037eaedb52d6319e8c670bc6cd7d51'
from check51 import compare
comparison=compare((root/'ответы.json').read_bytes(),sha,(root/'ключ.json').read_bytes(),data)
assert not any(comparison.values())
assert subprocess.check_output([sys.executable,'-B',str(root/'baseline.py')])==(root/'baseline.json').read_bytes()
traces=json.loads((root/'trace.json').read_bytes())
replayed=0
for n,x in data.items():
    assert run(x)==traces[n]
    for inverse in (True,False):
        def price(a):return 20000-2*a if inverse else 2*a+17
        variant=[[price(o),price(l if inverse else h),price(h if inverse else l),price(c)] for o,h,l,c in x]
        mirror={'вверх':'вниз','вниз':'вверх','HL':'LH','LH':'HL'}
        for a,b in zip(traces[n],run(variant),strict=True):
            target=dict(a)
            for k in ('level','pullback'):
                if a[k]!=None:target[k]=price(a[k])
            if inverse:
                for k in ('trend','role1','role3'):target[k]=mirror.get(a[k],a[k])
            assert b==target,(n,target,b)
            replayed+=1
for broken in [[1,0,4,1],[True,3,1,2],[1,3,1,2,7]]:
    r=Reader()
    assert r.step(broken)['trend']=='не определено'
    assert all(r.step(x)['trend']=='не определено' for x in data['П1'])
print(len(comparison),'matches,',replayed,'transformed prefixes, 3 bad inputs, baseline and trace reproduced')

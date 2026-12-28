"""Reproduce only the synthetic stress cases from the independent review."""
from pathlib import Path
import sys
import numpy as np
from scipy.stats import beta
sys.path.insert(0,str(Path(__file__).resolve().parent))
import v5
import v6

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    for tag,n,expected in ((728,8640,((0,12,470),(0,22,281))),
                            (729,1200,((0,0,0),(4,49,900)))):
        for name,counts in zip(('missing','review'), expected):
            for length,want in zip((6,12,60), counts):
                rng=np.random.default_rng([tag,length,len(name)])
                wins=0
                batch=50 if tag==728 else 100
                for _ in range(2000//batch):
                    x,g=v5.fixture(rng,name,length,(batch,n))
                    code=(v6._score(x,g,6) if tag==728 else v5._check(x,g,(6,)))[0]
                    wins+=int((code==1).sum())
                print(tag,batch,name,length,wins,round(beta.ppf(.05,wins,2001-wins),5) if wins else 0)
                assert wins==want

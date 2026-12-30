"""Regression tests, not new episodes. Score C12 by original key, keep disputed reason separate."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from context import predict
from checks import verify
for group in ('a','b','c'):
    data=Path(group+'.txt').read_text().splitlines()
    key=json.loads(Path('key-'+group+'.json').read_bytes())
    assert len(key)==len(data)
    passed=0
    for i,(s,correct) in enumerate(zip(data,key),1):
        y=predict(s)
        verify(s,y)
        if group=='c' and i==12:
            assert y[0]==0 and 'цел' in y[1]
        else:
            assert correct==y[0],(group,i,y)
        passed+=correct==y[0]
    print(group,passed,len(key))

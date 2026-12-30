import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from prices import stream,snapshot
rows=[[i*60,'10','12','8','11'] for i in range(360)]
out=list(stream(rows))
assert len(out)==72 and out[-1][2]==[[1,2,3,4],[5,6,7,8],0,'equal']
assert [sum(x[0]==tf for x in out) for tf in [1,3,5,15]]==[45,15,9,3]
for tf in [1,3,5,15]:
    assert snapshot(rows[:8*tf],tf)[1]==8*tf*60
    assert len([x for x in stream(rows[:8*tf-1]) if x[0]==tf])==0
    if tf>1:
        try:snapshot(rows[1:8*tf+1],tf)
        except ValueError:pass
        else:raise AssertionError('bad alignment')
for bad in (rows[1:],rows[:34]+rows[35:],rows[:72]+rows[71:],rows[:8]+[[480,'12','11','8','9']]):
    try:list(stream(bad))
    except ValueError:pass
    else:raise AssertionError('bad minute input')
print('72 cases per complete window. Alignment, gap, duplicate, malformed prices, incomplete end and ties checked.')

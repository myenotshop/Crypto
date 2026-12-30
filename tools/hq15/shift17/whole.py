"""Extend individual context boundaries outwards when they bisect a cue."""
from pathlib import Path
from bisect import bisect_right
import sys,csv
here=Path(__file__).resolve().parent
def read(p):
    with p.open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
t=read(here.parent/'school79/timeline.tsv')
start=[int(r['start_ms'])*16 for r in t];end=[int(r['end_ms'])*16 for r in t]
def adjust(x,right):
    j=bisect_right(start,x)-1
    if j>=0 and start[j]<x<end[j]:return end[j] if right else start[j]
    return x
def produce():
    if not __debug__:raise RuntimeError('assertions required')
    rows=read(here/'context.tsv')
    assert len(rows)==2325 and len(t)==2324
    changed=0
    for i,r in enumerate(rows):
        a,b=int(r['context_start']),int(r['context_end_exclusive'])
        x,y=adjust(a,False),adjust(b,True)
        assert int(r['after_cue'])==i and 0<=x<=a<b<=y<=109763243
        assert not any(p<x<q or p<y<q for p,q in zip(start,end))
        assert r['second_audio']=='open'
        changed+=int((a,b)!=(x,y))
        r.update(context_start=x,context_end_exclusive=y)
    print('contexts',len(rows),'expanded',changed,'cuts within a cue 0, second audio open 2325')
    return rows
if __name__=='__main__':
    rows=produce()
    if '--export' in sys.argv:
        with (here/'whole.tsv').open('x',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
            w.writeheader();w.writerows(rows)
    else:assert read(here/'whole.tsv')==[{k:str(v) for k,v in r.items()} for r in rows]

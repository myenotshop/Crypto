from pathlib import Path
import sys,hashlib,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from inspect57 import historical,day,scan
from discover import stepper,backward,negatives
def compare(sym,bars,ts):
    prev=scan(bars,ts)['hits']
    old={(r['anchor'],r['point'],r['known'],'up' if r['role']=='HL' else 'down') for r in prev}
    active=set(stepper(bars))
    fresh=set(backward(bars))
    if active!=fresh:raise ValueError((sym,len(active),len(fresh),sorted(active^fresh)[:5]))
    for i in sorted({q for a,b,c,d in active for q in (c-1,c)}|set(range(30,len(bars),30))):
        assert set(stepper(bars[:i]))=={x for x in active if x[2]<=i}
    def rows(seq):
        return [dict(anchor=day(ts[a-1]),edge=day(ts[b-1]),known=day(ts[t-1]),side=d)
                for a,b,t,d in sorted(seq,key=lambda x:(x[2],x[0]))]
    return dict(base=len(old),mechanical=len(active),retained=len(active&old),
        additional=rows(active-old),unmatched_previous=rows(old-active),census=negatives(bars))
if __name__=='__main__':
    print(json.dumps({name:compare(name,d,t) for name,d,t in historical(sys.argv[1])},indent=2))

"""Extra practice cases, already seen prices, never appended to the exam."""
import csv,sys,json
from pathlib import Path
from collections import Counter
from itertools import groupby
import run
root=Path(sys.argv[1]);run.setup(root)
sys.path[:0]=[str(root/'practice78'),str(root/'practice79'),str(root/'practice81'),str(root/'practice80'),*sys.argv[4:5]]
import second,ask79
wait={'ждать':'направление'}
expected={'периоды':{'15m':wait,'1h':wait},'старший':wait}
opt=dict(second.BASE,moving='замена')
def scenarios(a):
    b=second.hours(a)
    if not (len(a)==720 and len(b) in (179,180)):return False
    if b!=ask79.hours(a):raise ValueError('hours')
    s=second.structure(a,opt);h=second.structure(b,opt)
    return s['ever'] and h['ever'] and not s['dir'] and not h['dir'] and s['log'][-1][0]=='слом'
f=list(csv.DictReader(open('inputs.csv')))
active={x['name'] for x in f if x['zeros']=='0'}
# Order by source, not profitability. Use no outcome columns.
events=[(q['sym'],q['month'],int(q['t'])) for q in csv.DictReader(open('events.csv')) if q['kind']=='BOS' and q['h1dir']=='0']
seen=set();tests=[];n=Counter()
for (sym,month),listing in groupby(sorted(events),key=lambda x:x[:2]):
    file=sym+'-15m-'+month+'.zip'
    if sym in seen or file not in active:continue
    path=Path(sys.argv[2 if month<'2026-10' else 3])/file
    picks=[z for z in listing if z[2]>=int(__import__('datetime').datetime.fromisoformat(month+'-01T00:00:00+00:00').timestamp())+720*900]
    if not picks:continue
    r=run.read(path)
    for _,_,t in picks:
        j=(t-r[0][0])//900;rows=[z[:5] for z in r[j-720:j]]
        assert len(rows)==720 and rows[-1][0]+900==t
        n['tried']+=1
        if not scenarios(rows):continue
        seen.add(sym)
        tests.append((file,t,rows))
        break
    if len(tests)==20:break
print('candidates examined',n['tried'],'selected',len(tests))
out=[]
for file,t,rows in tests:
    given={'вопрос':'12','свечи':rows}
    actual=ask79.solve(given)
    high=1+max(r[2] for r in rows)
    mirror=[[u,high-o,high-l,high-h,high-c] for u,o,h,l,c in rows]
    m=ask79.solve(given|{'свечи':mirror})
    assert second.answer(mirror,given,opt)==expected
    out.append(dict(file=file,end_exclusive=t,matched=int(actual==expected),mirror=int(m==expected)))
print('double wait',sum(x['matched'] for x in out),'mirror',sum(x['mirror'] for x in out))
run.write('pairs.csv',out)

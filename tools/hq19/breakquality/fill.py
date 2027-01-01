"""Extra exercises for the seven other underfilled cells. Not a new blind exam."""
import csv,sys,json
from pathlib import Path
from collections import Counter
import run
root=Path(sys.argv[1]);run.setup(root)
sys.path[:0]=[str(root/'practice78'),str(root/'practice79'),str(root/'practice81'),str(root/'practice80'),*sys.argv[4:5]]
import second,ask79,mover77
opt=dict(second.BASE,moving='замена')
need=Counter({(1,-1):4,(1,0):5,(-1,1):3,(-1,0):9,(0,1):12,(0,-1):4,'up':14})
used={z['file'].split('-15m-')[0] for z in csv.DictReader(open('pairs.csv'))}
active=sorted(z['name'] for z in csv.DictReader(open('inputs.csv')) if z['zeros']=='0')
cases=[];seen=Counter()
def cases_for(r):
    if need['up']:
        for i in range(160,len(r)+1,160):
            w=r[i-160:i];q={'вопрос':'02.3'}
            seen['movement']+=1
            a=second.answer(w,q,opt)
            if a.get('тип')=='імпульсний' and a['опори']['кінець'][1]>a['опори']['початок'][1]:
                yield 'up',w,a
    if sum(need.values())>need['up']:
        for i in range(720,len(r)+1,720):
            w=r[i-720:i];q={'вопрос':'12'}
            seen['pair']+=1
            a=second.answer(w,q,opt)
            u=tuple(a['периоды'][s].get('направление',0) for s in ('15m','1h'))
            if need[u] and all(second.structure(v,opt)['ever'] for v in (w,second.hours(w))):
                yield u,w,a
for name in active:
    sym,mo=name.split('-15m-')
    if sym in used:continue
    r=[x[:5] for x in run.read(Path(sys.argv[2 if mo<'2026-10' else 3])/name)]
    item=next(cases_for(r),None)
    if item:
        k,w,a=item;used.add(sym);need[k]-=1;cases.append((name,k,w,a))
    if not sum(need.values()):break
print('checked',seen,'selected',len(cases),'short',sum(need.values()),need)
results=[]
for name,k,w,a in cases:
    b=mover77.solve(w) if k=='up' else ask79.solve(dict(вопрос='12',свечи=w))
    results.append(dict(file=name,t=w[0][0],n=len(w),kind=str(k),matched=int(a==b),second=a,original=b))
print('matched',sum(z['matched'] for z in results),'/',len(results))
print([z for z in results if not z['matched']][:2])
Path('additional.json').write_text(json.dumps(results,ensure_ascii=False,indent=1))

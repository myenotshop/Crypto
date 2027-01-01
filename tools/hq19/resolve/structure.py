"""Проверка преподавателями, не код ученика. Сначала расчёт по префиксам на Python, затем сверка с отдельным вариантом Светочки, включая номера трёх тел."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,subprocess
def tick(s):return int(datetime.fromisoformat(s.replace('Z','+00:00')).replace(tzinfo=timezone.utc).timestamp()*1000)
def dt(t):return datetime.fromtimestamp(t/1000,timezone.utc).strftime('%m-%d %H:%M')
def run(r,threshold=0):
 # Никакой замены прежних сообщений задним числом. Свечи получают последовательные номера.
 def extreme(a,b,d):
  col=2 if d==1 else 3
  j=max(range(a,b+1),key=lambda j:(d*r[j][col],j))
  return j,r[j][col]
 def turn(a,b,d):
  k,v=extreme(a,b,d)
  prev=None;n=0
  for j in range(k,b+1):
   p=d*r[j][4]
   if p>=d*r[j][1]:continue
   n=n+1 if prev is None or p<prev else 1
   prev=p
   if n>=3:return k,v
  if threshold and side==d and a<k<b:
   fall=d*(v-extreme(k+1,b,-d)[1]);leg=d*(v-base[1])
   if leg>0 and fall*10>=threshold*leg:return k,v
 def hit(line,d):
  return line is not None and o!=c and max(d*(o-line[1]),d*(c-line[1]))>0
 side=0;history=[];conf=[];bos=[];events=[]
 for i,(_,o,h,l,c) in enumerate(r):
  if not side:
   peaks=[(p,s) for s in (1,-1) if (p:=turn(0,i,s))]
   if peaks:
    base,s=max(peaks,key=lambda pp:pp[0][0]);side=-s;guard=base
    events.append([i,'начало',*base,None,None,[]])
   continue
  current=history[-1] if history else None
  if hit(current,side):conf.append(i)
  if hit(guard,-side):bos.append(i)
  if len(conf)==3:
   pull=extreme(history[0][0]+1,i,-side)
   # Минимум до переноса восстанавливает более раннее начало отката, но уровень CONF остаётся тем, который действительно пересекли.
   anchor=next(p for p in reversed(history) if p[0]<pull[0])
   events.append([i,'продолжение',*pull,anchor[0],current[1],conf])
   base=guard=pull
  elif len(bos)==3:
   events.append([i,'слом',None,None,*guard,bos])
   guard=current;base=current or extreme(base[0],i,side);side=-side
  else:
   top=turn(base[0],i,side)
   if top and top[0]!=base[0] and top!=current:
    history.append(top);conf=[]
    events.append([i,'точка',*top,None,None,[]])
   continue
  history=[];conf=[];bos=[]
 return events
def examples(root):
 p,q,extra=[json.loads((root/j).read_text()) for j in ('points.json','prices.json','cache/extra.json')]
 for title,name in [('BTC30','02.4 рост'),('BTC6','02.5 рост'),('BTC8','02.5 снижение')]:
  m=p[name];rows=[r for r in q[name] if tick(m['начало'])<=r[0]<=tick(m['конец'])]
  yield title,rows,[tick(x[1]) for x in m['точки']]
 yield 'SUI4',[r for r in extra['SUI4h'] if r[0]<=tick('2025-01-13T08:00Z')],list(map(tick,['2024-12-06T08:00','2024-12-09T20:00','2024-12-16T00:00','2024-12-20T12:00','2025-01-06T16:00']))
 yield 'BTCday',[r for r in extra['BTC'] if r[0]<=tick('2021-05-18')],[tick('2021-'+x) for x in '01-08 01-22 02-21 02-28 03-13 03-25 04-14 04-25 05-10'.split()]
def test(root):
 cases=list(examples(root));samples=[];logs=[];meta=[]
 for name,r,targets in cases:
  for t in [0,4,5,6,7]:
   for s in [1,-1]:
    rows=r if s==1 else [[w,-o,-l,-h,-c] for w,o,h,l,c in r]
    logs.append(run(rows,t));samples.append([rows,t]);meta.append((name,targets,s))
 other=json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('compare.js')),str(root)],input=json.dumps(samples).encode()))
 wrong=0;aliases=0
 for (name,targets,s),(r,t),log,z in zip(meta,samples,logs,other,strict=True):
  if log!=z:
   wrong+=1
   if wrong<=4:print('diff',name,t,s,next(((a,b) for a,b in zip(log,z) if a!=b),(len(log),len(z))))
  for j in (len(r)//3,len(r)//2,len(r)-4):
   assert run(r[:j],t)==[e for e in log if e[0]<j]
  if s==-1:continue
  points=set();tip=None;breaks=[]
  for i,kind,k,v,start,line,hit in log:
   if kind=='точка':tip=k
   if kind=='начало':points.add(k)
   if kind=='продолжение':
    points.update([start,k]);tip=None
    if start is not None and line not in r[start][2:4]:aliases+=1
   if kind=='слом':
    if tip is not None:points.add(tip)
    tip=None;breaks.append((dt(r[start][0]),dt(r[i][0]),line))
   if hit:assert len(hit)==3 and sorted(set(hit))==hit and hit[-1]==i
  if tip is not None:points.add(tip)
  got={r[k][0] for k in points}
  print(name,t,len(set(targets)&got),'/',len(targets),'extra',len([x for x in got if targets[0]<x<targets[-1] and x not in targets]),'BOS',breaks[-1:])
 print(subprocess.check_output(['node',str(Path(__file__).with_name('checklines.js')),str(root)],input=json.dumps(samples).encode()).decode().strip())
 print('different histories',wrong,'of',len(samples),'prefix checks',len(samples)*3,'anchors different from breached price',aliases)
 assert not wrong
if __name__=='__main__':test(Path(sys.argv[1]))

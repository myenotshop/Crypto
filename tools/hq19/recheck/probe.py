"""Separate phases: prepare, pupil, score. Paths relative to research workspace."""
import sys,json,calendar,hashlib,collections
from pathlib import Path
from datetime import datetime,timezone
from itertools import groupby
D=Path(__file__).parent
folder=Path('vault/fresh')
sys.path[:0]=['repo/tools/hq15/practice80','exam']
from prices import load
def dump(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return [json.loads(l) for l in p.read_text().splitlines()]
def save(p,x):
 with p.open('x') as f:
  for a in x:print(dump(a),file=f)
spec=['12','02.3','график','1','2','3','4','5.1','5.2','6','7','8','9','10','11']
tasks=D/'questions2.jsonl';sealed=Path('vault/sealed2.jsonl');seal=D/'sealed2.sha256';answers=D/'first.jsonl'
def prepare():
 sys.path.insert(0,'working82/practice81')
 import second,safehold as hold
 opt=dict(second.BASE,moving='замена')
 drop=collections.Counter(); qs=[];keys=[];valid=0;reasons=collections.Counter()
 inputs=(D/'input.log').read_text().splitlines()
 assert len(inputs)==120
 for k,ln in enumerate(inputs):
  name,check=ln.split(' ',1);p=folder/name
  if not p.exists():drop['archive_missing']+=1;continue
  assert sha(p)==check
  load.cache_clear();rows=load(p);m=int(p.stem[-2:])
  start=int(datetime(2024,m,1,tzinfo=timezone.utc).timestamp())
  if len(rows)!=96*calendar.monthrange(2024,m)[1] or any(t!=start+900*j or l>min(o,c) or max(o,c)>h for j,(t,o,h,l,c) in enumerate(rows)) or 20*sum(r[2]==r[3] for r in rows)>len(rows):
   drop['bad_month']+=1;continue
  valid+=1;pos=0
  for q in spec:
   size={'12':720,'график':200,'02.3':160}.get(q,132)
   bars=rows[pos:pos+size];pos+=size;assert len(bars)==size
   t={'вопрос':q}
   if q in ('5.1','5.2'):t['вид']=['линия слома','линия продолжения'][k%2]
   if q=='8':t['вид']='линия слома'
   if q=='11':t['вид']='направление структуры'
   if q in ('9','график'):t['начало']=bars[-21 if q=='9' else -60][0]
   if q=='12' and any(not second.structure(x,opt)['ever'] for x in (bars,second.hours(bars))):
    drop['pair no former direction']+=1;continue
   value=second.answer(bars,t,opt)
   if value!=second.answer(bars,t,dict(opt,tie='first')):drop['equal edge']+=1;continue
   ver=hold.verdict(bars,t,value)
   if ver!=value:drop[ver["ждать"]]+=1;reasons[q]+=1;continue
   i=f'{k+1:03d}-{q}';qs.append([i,name,pos-size,size,t]);keys.append([i,value])
 print("by question", reasons)
 print(valid,'months',valid*15,'raw',len(qs),'eligible',drop,collections.Counter(t['вопрос'] for *_,t in qs))
 save(tasks,qs);save(sealed,keys);seal.write_text(sha(sealed)+'\n')
 print('key',sha(sealed),'questions',sha(tasks))
def pupil():
 sys.path[:0]=['vault/copy/practice'+k for k in ('82','79','78','75','74/move','73')]
 import ask78,ask79,mover77
 def solve(t,r):
  q=t['вопрос']
  if q=='02.3':return mover77.solve(r)
  if q in ('12','график'):return ask79.solve(dict(t,свечи=r))
  def one(w):return ask78.solve(dict(t,вид=t.get('вид'),начало=t.get('начало',w[0][0]),свечи=w))
  return [one(r[:-1]),one(r)] if q=='10' else one(r)
 got=[]
 for name,items in groupby(read(tasks),key=lambda x:x[1]):
  load.cache_clear();rows=load(folder/name)
  for i,_,a,n,t in items:
   try:y=solve(t,rows[a:a+n])
   except Exception as e:y={'сбой':str(e)}
   got.append([i,y])
 save(answers,got);print(len(got),'first',sha(answers))
def score():
 assert sha(sealed)==seal.read_text().strip()
 want=read(sealed);got=read(answers);qs=read(tasks)
 assert len(qs)==len(want)==len(got)==len(dict(want))
 counts=collections.defaultdict(collections.Counter)
 for (i,name,_,_,t),(j,y),(k,z) in zip(qs,want,got):
  assert i==j==k
  for g in (t['вопрос'],'all'):
   d=counts[g];d['n']+=1;d['exact']+=y==z
   if isinstance(y,dict):
    d['wait']+=int('ждать' in y);d['none']+=int('нет' in y)
    if 'точки' in y:d['points']+=len(y['точки']);d['events']+=len(y['события'])
  if y!=z:print(i,name,dump(y),dump(z))
 for g,d in counts.items():print(g,dict(d))
if __name__=='__main__':{'prepare':prepare,'pupil':pupil,'score':score}[sys.argv[1]]()

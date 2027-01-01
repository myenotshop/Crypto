import probe as p
from probe import Path,sys,sha,read,save,collections,calendar,datetime,timezone
D=p.D
def folder(name):return Path('vault/test23' if '2023' in name else 'vault/fresh')
def prepare():
 sys.path.insert(0,'working82/practice81')
 import second,safehold
 opt=dict(second.BASE,moving='замена')
 qs=[];keys=[];drop=collections.Counter();ok=collections.Counter()
 def take(id,name,a,r,t,positive=False):
  y=second.answer(r,t,opt)
  if positive and ('нет' in y or 'ждать' in y):return False
  if y!=second.answer(r,t,dict(opt,tie='first')):drop['tie']+=1;return True
  check=safehold.verdict(r,t,y)
  if y!=check:drop[check['ждать']]+=1;return True
  qs.append([id,name,a,len(r),t]);keys.append([id,y]);ok[t['вопрос']]+=1
  return True
 for yr,f in [(2024,'input.log'),(2023,'input23.log')]:
  inputs=(D/f).read_text().splitlines()
  assert len(inputs)==120
  for k,line in enumerate(inputs):
   name,h=line.split(' ',1);path=folder(name)/name
   if not path.exists():drop['missing']+=1;continue
   assert sha(path)==h
   p.load.cache_clear();b=p.load(path);m=int(path.stem[-2:])
   start=int(datetime(yr,m,1,tzinfo=timezone.utc).timestamp())
   if len(b)!=96*calendar.monthrange(yr,m)[1] or any(t!=start+900*j or l>min(o,c) or max(o,c)>h for j,(t,o,h,l,c) in enumerate(b)) or 20*sum(r[2]==r[3] for r in b)>len(b):
    drop['bad']+=1;continue
   if yr==2024:
    for a in range(2664,len(b)-199,200):take(f'C{k:03}-{a}',name,a,b[a:a+200],{'вопрос':'график','начало':b[a+140][0]})
    continue
   for a in range(0,1600,160):take(f'M{k:03}-{a}',name,a,b[a:a+160],{'вопрос':'02.3'})
   r=b[1600:2040];ls=second.structure(r,opt)['log']
   for q,kind in [('3','точка хода'),('4','продолжение'),('5.2','продолжение'),('5.2','слом'),('6','продолжение'),('7','слом')]:
    t={'вопрос':q}
    if q=='5.2':t['вид']='линия '+('слома' if kind=='слом' else 'продолжения')
    for e,_,_,i in ls:
     if i>=79 and e==kind and take(f'P{k:03}-{q}-{kind}',name,1600,r[:i+1],t,True):break
    else:drop['no positive '+q]+=1
 save(p.tasks,qs);save(p.sealed,keys);p.seal.write_text(sha(p.sealed)+'\n')
 print(len(qs),ok,drop,sha(p.tasks),sha(p.sealed))
def pupil():
 sys.path[:0]=[str(D)]+['vault/copy/practice'+k for k in ('82','75','74/move','73')]
 import ask78,ask79,mover77
 assert Path(ask79.__file__).resolve()==(D/'ask79.py').resolve()
 got=[]
 for i,name,a,n,t in read(p.tasks):
  r=p.load(folder(name)/name)[a:a+n];q=t['вопрос']
  try:
   y=mover77.solve(r) if q=='02.3' else ask79.solve(dict(t,свечи=r)) if q in ('график','12') else [ask78.solve(dict(t,вид=None,начало=r[0][0],свечи=x)) for x in [r[:-1],r]] if q=='10' else ask78.solve(dict(t,вид=t.get('вид'),начало=t.get('начало',r[0][0]),свечи=r))
  except Exception as e:y={'сбой':str(e)}
  got.append([i,y])
 save(p.answers,got);print(len(got),sha(p.answers))
if __name__=='__main__':
 phase=sys.argv[1]
 if phase=='regress':
  p.answers=Path('vault/regress.jsonl')
  pupil();p.score()
 else:
  p.tasks=D/'tasks3.jsonl';p.answers=D/'answers3.jsonl';p.sealed=Path('vault/key3.jsonl');p.seal=D/'sealed3.sha256'
  {'prepare':prepare,'pupil':pupil,'score':p.score}[phase]()

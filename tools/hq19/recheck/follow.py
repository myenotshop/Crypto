"""Отдельный тест 02.3 на остатке каждого месяца 2023, от индекса 2040 до конца по 160 подряд."""
import extra,probe as p,sys,collections
D=p.D
p.tasks=D/'tasks4.jsonl';p.answers=D/'answers4.jsonl';p.sealed=p.Path('vault/key4.jsonl');p.seal=D/'sealed4.sha256'
def select():
 sys.path.insert(0,'working82/practice81')
 import second,safehold
 opt=dict(second.BASE,moving='замена');keys=[];tasks=[];drop=collections.Counter()
 for k,line in enumerate((D/'input23.log').read_text().splitlines()):
  name,h=line.split();path=extra.folder(name)/name;assert p.sha(path)==h
  b=p.load(path)
  for a in range(2040,len(b)-159,160):
   r=b[a:a+160];t={'вопрос':'02.3'};i=f'F{k:03}-{a}'
   value=second.answer(r,t,opt)
   if value!=second.answer(r,t,dict(opt,tie='first')):drop['tie']+=1;continue
   test=safehold.verdict(r,t,value)
   if test!=value:drop[test['ждать']]+=1;continue
   tasks.append([i,name,a,160,t]);keys.append([i,value])
 p.save(p.tasks,tasks);p.save(p.sealed,keys);p.seal.write_text(p.sha(p.sealed)+'\n')
 print(len(tasks),drop,p.sha(p.tasks),p.sha(p.sealed))
def get(src):
 sys.path[:0]=['vault/copy/practice'+k for k in ('82','75','74/move','73')]
 import motion
 return [[i,motion.solve(p.load(extra.folder(name)/name)[a:a+n])] for i,name,a,n,t in p.read(src) if t['вопрос']=='02.3']
def run():
 p.save(p.answers,get(p.tasks));print(len(p.read(p.answers)),p.sha(p.answers))
def test():
 for src,key in [('questions2','key'),('tasks3','key3')]:
  old=dict(p.read(D/(key+'.jsonl')));g=get(D/(src+'.jsonl'))
  print(src,len(g),[i for i,x in g if x!=old[i]])
if __name__=='__main__':{'prepare':select,'pupil':run,'score':p.score,'regress':test}[sys.argv[1]]()

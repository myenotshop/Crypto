from pathlib import Path
import csv,collections,re,json
d=Path(__file__).parent
def read(p):return list(csv.reader(p.read_text().splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE))[1:]
def ids(x):return list(map(int,re.findall('[0-9]+',x)))
rows=read(d/'trace.tsv')
assert [int(x[0]) for x in rows]==list(range(1,2325))
cards=read(Path('vault/tools/hq15/school103/scope.tsv'))
ex=collections.defaultdict(list);context=collections.defaultdict(list);back=collections.defaultdict(list)
for r in rows:
 for n in ids(r[7]):ex[n].append(r)
 for n in ids(r[8]):context[n].append(r)
 for n in ids(r[6]):back[n].append(r)
assert sorted(ex)==list(range(1,138))
def join(a):return ','.join(map(str,sorted(set(a)))) or '-'
def union(rs,j):return join(k for r in rs for k in ids(r[j]))
def evidence(rs):return sum(x[10]!='-' or x[11]!='-' for x in rs)
with (d/'episodes.tsv').open('w') as f:
 print('эпизод','SRT_адрес','SRT_контекст','карточки_в_обоих','PNG_в_обоих','клипы_в_обоих','реплик_с_изображением_по_адресу',sep='\t',file=f)
 for i in sorted(ex):
  a=ex[i];b=context[i];print(i,union(a,0),union(b,0),union(a+b,6),union(a+b,10),union(a+b,11),evidence(a),sep='\t',file=f)
print('episodes',len(ex),'direct evidence',sum(bool(evidence(a)) for a in ex.values()),'incl context',sum(bool(evidence(a+context[i])) for i,a in ex.items()))
assert len(cards)==89
with (d/'cards.tsv').open('w') as f:
 print('карточка','тема','SRT','эпизоды_прямые','эпизоды_по_контексту','реплик_с_изображением','связанные_проверки_темы_без_автозачёта',sep='\t',file=f)
 for num,s,title,*_ in cards:
  a=back[int(num)];tests={'02.1':'словарь вне повторного балла','02.2':'1,11,12','02.3':'02.3,9,context','02.4':'1,2,3,4,график,context','02.5':'5.1,5.2,6,7,8,10,edges,context','02.6':'edges','02.7':'график,11,12'}[s]
  print(num,s+' '+title,union(a,0),union(a,7),union(a,8),evidence(a),tests,sep='\t',file=f)
print('cards with linked cues',sum(bool(x) for x in back.values()),'of',len(cards))
for tasks,want,answers in [('questions2','key','first'),('tasks3','key3','answers3'),('tasks4','key4','answers4')]:
 get=lambda f:list(map(json.loads,(d/(f+'.jsonl')).read_text().splitlines()))
 counts=collections.Counter()
 for (i,name,idx,n,t),(j,y),(k,z) in zip(get(tasks),get(want),get(answers),strict=True):
  assert i==j==k
  if isinstance(y,dict):
   for field in ('события','точки'):counts.update(e[0] for e in y.get(field,[]))
   if 'роль' in y:counts['только вопрос '+y['роль']]+=1
   if t['вопрос']=='02.3':counts[y.get('тип',y.get('ждать'))]+=1
   if y!=z:counts['ошибка '+t['вопрос']]+=1
   if t['вопрос']=='12':
    left,right=y['периоды'].values()
    counts['ТФ пропуск' if 'ждать' in left or 'ждать' in right else 'ТФ совпали' if left==right else 'ТФ конфликт']+=1
 print(tasks,counts)

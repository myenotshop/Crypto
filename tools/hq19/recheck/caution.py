"""Надстройка для копии. Раздельно пишет структурное событие, последующие сведения и причины ожидания.
Значение weak приходит из оценки контекста, не из выдуманного порога размера свечи."""
import sys,collections
from probe import read,D,folder,load
sys.path[:0]=[str(D)]+['vault/copy/practice'+k for k in ('82','75','74/move','73')]
import mover77,ask79,ask78
def caution(*,event=None,direction=0,senior=0,weak=None,returned=False,unclear=False):
 reasons=[]
 if not direction:reasons.append('нет направления')
 if not senior:reasons.append('старший неясен')
 elif direction and senior!=direction:reasons.append('разные направления')
 if weak is True:reasons.append('слабые свечи')
 if weak is None:reasons.append('сила не оценена')
 if unclear:reasons.append('спорный уровень')
 if returned:reasons.append('последующий возврат')
 return dict(событие=event,старший=senior,причины=reasons,вывод='ждать' if reasons else 'только структура')
def test():
 counts=collections.Counter()
 for i,name,a,n,t in read(D/'questions2.jsonl'):
  q=t['вопрос']
  if q not in ('11','12'):continue
  r=load(folder/name)[a:a+n]
  if q=='11':
   state=mover77.pupil.read(r)
   b=ask78.solve(dict(t,начало=r[0][0],свечи=r))
   if state['sure'] and not state['direction']:
    assert b=={'ждать':'направление'}
    counts['было, сейчас нет']+=1
    if any(e['kind']=='слом' for e in state['log']):counts['в том числе был слом']+=1
   continue
  z=ask79.solve(dict(t,свечи=r));l,h=[x.get('направление',0) for x in z['периоды'].values()]
  v=caution(direction=l,senior=h,weak=False)
  assert z['старший']==z['периоды']['1h']
  assert (v['вывод']=='ждать')==(l!=h or not l)
  counts['конфликт' if h*l<0 else 'нет данных' if not h*l else 'согласие']+=1
 # Входная отметка слабости подана явно. Проверяем, что она не стирает событие.
 for s in [1,-1]:
  for j in range(1,21):
   line=mover77.Line(10000,0,0,s)
   data=[(0,j),(-j,-2*j),(j,0),(0,-j),(j,-j),(-j,-2*j)]
   event=None
   for k,(o,c) in enumerate(data):
    if line.feed(k,10000+s*o,10000+s*c):event=('пробой',k)
    if k<4:assert event is None
    else:
     assert event==('пробой',4)
     for weak in (True,False,None):
      g=caution(event=event,weak=weak,direction=s,senior=s,returned=k==5)
      assert g['событие']==event and (g['вывод']=='ждать')==(k==5 or weak is not False)
     assert caution(event=event,weak=False,direction=s,senior=s,unclear=True)['вывод']=='ждать'
   counts['выход, слабость, возврат']+=1
 print(counts)
if __name__=='__main__':test()

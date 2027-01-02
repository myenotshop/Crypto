"""Сверка подписей в двух старых журналах. Исходные записи показа и зума не реконструируются."""
import csv,sys,re
from pathlib import Path
from collections import Counter
if not __debug__:raise RuntimeError('Не отключайте проверки')
def table(p):return list(csv.DictReader(Path(p).open(encoding='utf8'),delimiter='\t'))
prev,screen,now,review=map(table,sys.argv[1:])
assert len(prev)==len(screen)==len(now)==65
obs={r['SRT']:r for r in review}
desc=Counter();numbers=[]
for x,y,z in zip(prev,screen,now,strict=True):
 n=x['SRT'];k=x['кадр'];r=obs[n]
 assert {**x,'байты_SHA256':'да'}==z
 assert n==y['№'] and k==r['кадр'] and y['мс']==r['начало']+'-'+r['конец']
 assert x['описание_реплики']==y['вывод']
 sides=''.join(a for a in 'AB' if re.search(r'(?:^| ‖ )'+k+': ',y[a+'_внутри'])) or '-'
 assert sides==x['описание_номера']
 if sides!='-':numbers.append(n)
 desc[sides]+=1
print('Описание точного номера',desc,'SRT',','.join(numbers))

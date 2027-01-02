"""Аргументы: index.tsv из a5f1da30, screen.tsv из этой ветки, look.tsv и clock.py из f891f9e3."""
import ast,collections,csv,sys
from pathlib import Path
if not __debug__:raise RuntimeError('Не отключайте проверки')
def table(p):return list(csv.DictReader(Path(p).open(encoding='utf8'),delimiter='\t'))
def verify(index,left,right,clock):
 assert len(index)==len(left)==len(right)==len(set(r['SRT'] for r in left))==73
 c=collections.Counter()
 times=[]
 for row,x,y in zip(index,left,right,strict=True):
  assert row['SRT']==x['SRT']==y['SRT'] and row['frame']==x['кадр']==y['кадр']
  assert row['sha256']==x['SHA256']
  n=int(row['SRT'])
  period='4ч' if n<=259 else 'Н' if n in (1224,1276) else '1ч' if n==1973 else '5м' if n==1253 else 'Д'
  assert period==y['период']
  status=y['связь_с_речью']
  c['показано или сходится' if status in ('показано','сходится','смысл сходится') else status]+=1
  h,m,s=map(int,clock[str(n)].split(':'))
  times.append((h*3600+m*60+s)*60-int(row['frame']))
  if n==1973:assert all('ifvg 4h' in value.lower() for value in (x['наблюдение_и_граница'],y['фактический_показ']))
 assert max(times)-min(times)<=60
 return c,round((max(times)-min(times))/60,2)
index,a,b=map(table,sys.argv[1:4])
txt=Path(sys.argv[4]).read_text()
seq=ast.literal_eval(ast.parse(txt).body[2].value.func.value).split()
clock=dict(zip(seq[::2],seq[1::2],strict=True))
assert len(clock)==73
print('Порядок, адрес и период 73/73, группы Светочки и разброс часов в секундах',verify(index,a,b,clock))
for key,wrong in [('кадр','0'),('период','Д'),('SRT','1027')]:
 bad=[dict(r) for r in b];next(r for r in bad if r['SRT']=='1224')[key]=wrong
 try:verify(index,a,bad,clock)
 except AssertionError:continue
 raise ValueError(key)
print('Отклонены три неверные привязки')

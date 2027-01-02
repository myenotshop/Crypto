"""Проверка вывода lines.py на повторных переносах. Запускать на ревизии 9b408ab5."""
import ast,io,sys,contextlib
from pathlib import Path
from datetime import datetime,timezone
if not __debug__:raise RuntimeError('Не отключайте проверки')
d=Path(sys.argv[1])
orig=(d/'lines.py').read_text()
tree=ast.parse(orig)
part=[r for r in tree.body if isinstance(r,ast.FunctionDef) and r.name in ('line','tops','show')]
assert len(part)==3
env={'D':lambda t:datetime.fromtimestamp(t/1000,timezone.utc).strftime('%d.%m %H:%M')}
exec(compile(ast.Module(part,type_ignores=[]),'lines.py','exec'),env)
def test(data):
 rows=[[i*3600000,o,h,l,c] for i,(o,h,l,c) in enumerate(data)]
 with contextlib.redirect_stdout(io.StringIO()) as log:
  env['show']('контроль',rows,[('HH',0)],len(rows)-1,1)
 return env['tops'](rows,0,1,len(rows)-1),log.getvalue().splitlines()[-1]
# Три уменьшающихся тела у каждого нового HH, затем три тела выше последнего.
rows=[]
for hi in [100,110,120]:
 rows.extend([(99-i,hi-i,97-i,98-i) for i in range(4 if hi==100 else 3)])
rows.extend([(121+i,123+i,120+i,122+i) for i in range(3)])
a,log=test(rows)
print(a,log)
assert a==[(0,3),(4,6),(7,9)] and 'с 01.01 07:00 действует 120' in log
print('Ошибка подписи воспроизведена. Для 120 признание 10:00. В 07:00 ещё действует 110.')
# Ограниченный вариант изменения строки сообщения. Момент события должен сохраниться.
env2=dict(env)
before='K(next(q for p, q in t if p != k))'
assert orig.count(before)==1
patch=ast.parse(orig.replace(before,'K(known)'))
exec(compile(ast.Module([p for p in patch.body if isinstance(p,ast.FunctionDef) and p.name=='show'],type_ignores=[]),'контроль.py','exec'),env2)
env=env2
b,log2=test(rows)
assert a==b and log2==log.replace('с 01.01 07:00','с 01.01 10:00')
print(b,log2)
assert 'события нет' in test(rows[:-1])[1]
assert 'с 01.01 07:00 действует 110' in test(rows[:7]+rows[-3:])[1]
print('Две замены, одна замена, остановка до третьего тела: контроль прошёл.')
txt=(d/'lines.txt').read_text()
assert 'до 15.06 16:00 | НЕ событие' in txt and 'с 05.05 06:00 действует 29551' in txt
history=(d/'branches.txt').read_text()
assert history.count('откат 28618.3 линия слома известна с')==3
for ts in ['15:30','17:30','18:00']:assert 'линия слома известна с 05-05 '+ts in history
print('Записи по 28 442, 29 551, 28 618,3 согласованы. Без повторного скачивания рынка.')

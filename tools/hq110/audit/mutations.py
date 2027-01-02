from pathlib import Path
import sys,re,json,runpy
a=runpy.run_path(str(Path(__file__).with_name('audit.py')))
P=a['HERE']
read=a['read']
d=a['inputs'](*map(Path,sys.argv[1:]))
base=json.loads(read(P/'snapshot.json'))
rows=read(P/'matrix.md')
table=a['table']
w=table(rows)
refs=dict(re.findall(r'^- ([A-Za-z0-9]+) · (.+)$',read(P/'references.md'),re.M))
def run(x=d,t=rows,f=refs):
    return a['compare'](a['inventory'](x),base,table(t),f,w,refs)
def reject(*args,**kw):
    try:run(*args,**kw)
    except ValueError:return 1
    raise RuntimeError('Не обнаружена подмена')
print('Контроль',run())
n=0
for k,(name,_,_) in base['items'].items():
    if not name.startswith('0'):continue
    line=next(s for s in d[name].splitlines() if s.startswith('- [ ] '+k+' · '))
    n+=reject({**d,name:d[name].replace(line+'\n','')})
print('Потери в ветвях',n)
n=0
for k in w:
    line=next(s for s in rows.splitlines() if s.startswith('| '+k+' |'))
    n+=reject(t=rows.replace(line+'\n',''))
print('Выпавшие решения',n)
mod=[
 ('01','[AI02](01.md#ai02). Если','[AI03](01.md#ai03). Если'),
 ('01','[K01](06.md#k01).','[K01](06.md#k02).'),
 ('01','AI01.01 ·','AI01.02 ·'),
 ('01','AI01.01 ·','AI01.01 · Изменено'),
 ('review','| Р01 |','| Р99 | Новое | Контроль | Метод |\n| Р01 |'),
 ('speed','| У16 |','| У01 |'),
 ('README','99%','97%'),
 ('Связи','## J00','## J01'),
 ('Требования','Вход подтверждён','Вход открыт')]
for name,x,y in mod:
    if x not in d[name]: raise ValueError(x)
    reject({**d,name:d[name].replace(x,y,1)})
for x,y in [('часть','принято'),('Л | С','Л | Л'),(' A1 |','  |'),(' A1 |',' A3 |'),(' A1 |',' XX |'),('AI01 |','AI02 |')]:
    reject(t=rows.replace(x,y,1))
reject(f={**refs,'A1':refs['A2']})
print('Подмены',len(mod)+7)
b=runpy.run_path(str(P/'sweep.py'))
balance=b['load'](P)
def bad(y):
    try:b['check'](balance,y,P)
    except ValueError:return
    raise RuntimeError('баланс принял подмену')
bad(balance[1:])
for overrides in [dict(state='accepted'),dict(key='Y'),dict(trigger=''),dict(state='verified'),dict(state='merged'),dict(node='NONE')]:
    bad(balance+[{**balance[0],**overrides}])
print('Защита баланса',7)

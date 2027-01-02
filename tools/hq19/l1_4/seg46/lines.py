"""Своя построчная разметка №309–584 по фразам против дополнения ef6d2b71.
прямо = смысл карточки сказан в самой фразе. рядом = только контраст или соседство.
python3 -IB lines.py <каталог segments.tsv и coverage.py> <каталог trace.tsv и cards.tsv>"""
import csv,sys,importlib.util
from pathlib import Path
from collections import Counter,defaultdict
ids=lambda v:set() if v=='-' else set(map(int,v.split(',')))
def tab(p):return list(csv.DictReader(open(p,encoding='utf8',newline=''),delimiter='\t'))
A,T=Path(sys.argv[1]),Path(sys.argv[2])
sp=importlib.util.spec_from_file_location('cov',A/'coverage.py');cov=importlib.util.module_from_spec(sp);sp.loader.exec_module(cov)
seg=tab(A/'segments.tsv');add=cov.expand(seg)
old={int(r['SRT']):ids(r['карточки'])&set(range(31,43)) for r in tab(T/'trace.tsv') if 309<=int(r['SRT'])<=584}
D,K,nxt={},{},309
for r in tab(Path(__file__).with_name('lines.tsv')):
    a,b=int(r['от']),int(r['до']);assert a==nxt<=b,r;nxt=b+1
    assert not ids(r['прямо'])&ids(r['рядом']),r
    for n in range(a,b+1):D[n],K[n]=ids(r['прямо']),ids(r['рядом'])
assert nxt==585
def runs(s):
    o=[]
    for n in sorted(s):
        if o and o[-1][1]==n-1:o[-1][1]=n
        else:o.append([n,n])
    return ' '.join(str(a) if a==b else f'{a}–{b}' for a,b in o) or '-'
def show(title,ps):
    g=defaultdict(set)
    for n,c in ps:g[c].add(n)
    print(f'\n{title}: {len(ps)}');[print(' ',c,runs(g[c])) for c in sorted(g)]
new=[(n,c) for n in add for c in add[n]-old[n]]
k=Counter('прямо' if c in D[n] else 'рядом' if c in K[n] else 'нет опоры' for n,c in new)
print('новых пар',len(new),dict(k))
show('новые пары без опоры во фразе',[(n,c) for n,c in new if c not in D[n]|K[n]])
show('новые пары только рядом',[(n,c) for n,c in new if c in K[n]])
show('прямая связь отсутствует и в старом указателе, и в дополнении',[(n,c) for n in D for c in D[n]-add[n]-old[n]])
show('прямая связь отсутствует в строке дополнения, но есть в старом',[(n,c) for n in D for c in (D[n]-add[n])&old[n]])
show('старая пара не повторена в дополнении, на копии осталась',[(n,c) for n in old for c in old[n]-add[n]])
show('  из них без опоры',[(n,c) for n in old for c in old[n]-add[n]-D[n]-K[n]])
got=[n for n in add if not ids([r for r in tab(T/'trace.tsv') if int(r['SRT'])==n][0]['карточки']) and add[n]]
print('\nиз',len(got),'впервые связанных реплик без прямой темы:',runs(n for n in got if not D[n]))
# порча, которую coverage.py должен был бы заметить
def caught(x):
    try:cov.validate(x,cov.invert(x));return False
    except ValueError:return True
miss=sum(not caught({m:(s-{c} if m==n else s) for m,s in add.items()}) for n,c in new)
print('\nудаление одной новой пары в обе стороны: пропущено',miss,'из',len(new))
empt=0;last=[]
for r in seg:
    if r['карточки']=='-':continue
    x={m:(set() if int(r['от'])<=m<=int(r['до']) else s) for m,s in add.items()}
    if not caught(x):empt+=1;last.append(r['от'])
print('обнуление карточек целого фрагмента: пропущено',empt,'из',sum(r['карточки']!='-' for r in seg))
sh=0;tot=0
for i in range(len(seg)-1):
    for d in (-1,1):
        q=[dict(r) for r in seg];e=int(q[i]['до'])+d
        if e<int(q[i]['от']) or e+1>int(q[i+1]['до']):continue
        q[i]['до'],q[i+1]['от']=str(e),str(e+1);tot+=1
        y=cov.expand(q)
        if y==add:tot-=1;continue
        sh+=not caught(y)
print('сдвиг границы на одну реплику, меняющий связи: пропущено',sh,'из',tot)

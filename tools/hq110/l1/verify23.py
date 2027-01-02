"""Проверяем все пары 31–42 по отдельной закреплённой таблице. Только локальная копия."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import csv,sys

HERE=Path(__file__).parent
S=set(range(309,585))
C=set(range(31,43))
roles=('прямо','рядом','отложено')

def check(ok):
    if not ok:raise ValueError('Несовпадение таблиц')

def read(path,digest):
    check(sha256(path.read_bytes()).hexdigest()==digest)
    with path.open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))

def ids(x):return set() if x=='-' else set(map(int,x.split(',')))

def decode(rows):
    labels={};n=309
    for r in rows:
        l,h=int(r['от']),int(r['до'])
        check(l==n and h>=n and r['основание'])
        n=h+1
        for role in roles:
            for c in ids(r[role]):
                for s in range(l,n):
                    check(c in C and (s,c) not in labels)
                    labels[s,c]=role
    check(n==585)
    return labels

def render(labels,old,trial):
    data=['реплика\tкарточка\tраньше\tпредложено_в_46\tвид\tснять_старую_прямую\tоснование']
    reason={s:r['основание'] for r in rows for s in range(int(r['от']),int(r['до'])+1)}
    for s,c in sorted(old|trial|set(labels)):
        key=(s,c);role=labels.get(key,'нет опоры')
        why=('Убрать широкую привязку. Другая тема фразы — ' if role=='нет опоры' else '')+reason[s]
        data.append('\t'.join(map(str,[s,c,int(key in old),int(key in trial),role,int(key in old and role!='прямо'),why])))
    return '\n'.join(data)+'\n'

def verify(mapping):
    check(mapping==reference)
    check({(c,s):v for (s,c),v in mapping.items()}==reverse)

def caught(mapping):
    try:verify(mapping)
    except ValueError:return 1
    raise AssertionError('изменение не обнаружено')

if __name__=='__main__':
    root=Path(sys.argv[1])
    t=read(root/'trace.tsv','9b5261123b0b774fdac033c8b6d55d27d0f8dce43d91cf1ebd90a36746025887')
    a=read(HERE/'segments.tsv','8060e4ce92ccb348997a21652175fa80c1477dbf731f748d94357efbaba2ab27')
    rows=read(HERE/'phrases.tsv','3117fe4128f5e2e7ed448b994f51f0fd2f98b30b3eee63195992d59b32c8bbb6')
    old={(int(r['SRT']),c) for r in t if int(r['SRT']) in S for c in ids(r['карточки'])&C}
    empty={int(r['SRT']) for r in t if int(r['SRT']) in S and not ids(r['карточки'])}
    trial={(s,c) for r in a for s in range(int(r['от']),int(r['до'])+1) for c in ids(r['карточки'])}
    labels=decode(rows)
    tab=render(labels,old,trial)
    if sys.argv[2:]==['--print']:
        print(tab,end='');sys.exit(0)
    locked=read(HERE/'links23.tsv','6f3f5f5f3dbf564a44346a6702cc866e25ee5efc26e3015ce9bf240af1aa1099')
    check(tab==(HERE/'links23.tsv').read_text(encoding='utf8'))
    reference={(int(r['реплика']),int(r['карточка'])):r['вид'] for r in locked if r['вид'] in roles}
    reverse={(int(r['карточка']),int(r['реплика'])):r['вид'] for r in locked if r['вид'] in roles}
    verify(labels)
    direct={k for k,v in labels.items() if v=='прямо'}
    new=trial-old
    got=empty&{s for s,c in new}
    print('rows',len(rows),'addresses',len(S),'distinct pairs in audit',len(locked),'roles',Counter(labels.values()))
    print('old',len(old),'retire direct',len(old-direct),'direct new vs old',len(direct-old))
    print('first 198',Counter(labels.get(k,'нет опоры') for k in sorted(new)))
    print('old empty',len(empty),'in trial',len(got),'now direct among trial',len(got&{s for s,c in direct}),'now direct among old empty',len(empty&{s for s,c in direct}))
    print('direct by card',sorted(Counter(c for s,c in direct).items()))
    previous={31:[448,449,450],32:[423,424],34:[433,556,557,558],39:[360,361,409,410],40:list(range(355,360)),41:list(range(551,556))}
    for c,ss in previous.items():
        for s in ss:
            check((s,c) not in old|trial)
            print('review',s,c,labels[s,c])
    print('pair deletions',sum(caught({k:v for k,v in labels.items() if k!=key}) for key in labels))
    print('absent promotions',sum(caught({**labels,(s,c):roles[0]}) for s in S for c in C if (s,c) not in labels))
    print('changed roles',sum(caught({**labels,k:r}) for k,v in labels.items() for r in roles if r!=v))
    for group in [a,rows]:
        wipe=shift=0
        for r in group:
            cut={k:v for k,v in labels.items() if not int(r['от'])<=k[0]<=int(r['до'])}
            if cut!=labels:wipe+=caught(cut)
        for i in range(len(group)-1):
            for d in (-1,1):
                j=int(group[i]['до'])
                if j+d<int(group[i]['от']) or j+d>=int(group[i+1]['до']):continue
                dst,src=(j+1,j) if d==1 else (j,j+1)
                changed={k:v for k,v in labels.items() if k[0]!=dst}
                changed.update({(dst,c):v for (s,c),v in labels.items() if s==src})
                if labels!=changed:shift+=caught(changed)
        print('partition',len(group),'cleared nonempty',wipe,'boundary changes affecting labels',shift)
    # Те же изменения исходной широкой разметки ловим при проверке её происхождения.
    initial={(int(r['реплика']),int(r['карточка'])) for r in locked if r['предложено_в_46']=='1'}
    check(initial==trial)
    def baseline_detects(y):
        if y==initial:raise AssertionError('Подмена источника прошла')
        return 1
    print('first version removed',sum(baseline_detects(trial-{k}) for k in new))
    print('first version cleared',sum(baseline_detects({k for k in trial if not int(r['от'])<=k[0]<=int(r['до'])}) for r in a if r['карточки']!='-'))
    nshift=0
    for l,r in zip(a,a[1:]):
        if l['карточки']==r['карточки']:continue
        for x,y in ((l,r),(r,l)):
            if x['от']==x['до']:continue
            n=int(x['до'] if x is l else x['от'])
            nshift+=baseline_detects({k for k in trial if k[0]!=n}|{(n,k) for k in ids(y['карточки'])})
    print('first version shifted',nshift)

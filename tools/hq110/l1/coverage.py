"""Дополнение к старым указателям 02.3. Только просмотр и контроль, без записи в исходные таблицы."""
import csv,sys,hashlib
from pathlib import Path
from collections import defaultdict

def require(ok):
    if not ok: raise ValueError('Проверить версию или полноту')

def table(path,digest=None):
    if digest: require(hashlib.sha256(path.read_bytes()).hexdigest()==digest)
    with path.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))

def ids(val):
    return set() if val=='-' else set(map(int,val.split(',')))

def invert(index):
    result=defaultdict(set)
    for n,cs in index.items():
        for card in cs: result[card].add(n)
    return dict(result)

def expand(rows):
    out={}
    for r in rows:
        first,end=int(r['от']),int(r['до'])
        require(first==309+len(out) and end>=first and r['роль'] and r['граница'])
        cards=ids(r['карточки'])
        require(cards<=set(range(31,43)))
        for s in range(first,end+1):out[s]=cards.copy()
    require(len(out)==276)
    return out

def validate(add,rev):
    require(invert(add)==rev)
    for a,b,card in [(322,329,32),(373,382,32),(394,408,34),(426,432,34),
                     (426,432,41),(433,441,40),(438,440,41),(466,472,32),
                     (517,519,34),(530,535,42),(564,569,32)]:
        require(all(card in add[n] for n in range(a,b+1)))
    require(all(not add[n] for n in range(473,500)))

def negative(fn):
    try:fn()
    except ValueError:return
    raise RuntimeError('пропущена порча')

def run(root):
    trace=table(root/'trace.tsv','9b5261123b0b774fdac033c8b6d55d27d0f8dce43d91cf1ebd90a36746025887')
    cards=table(root/'cards.tsv','60d50f4e7c40e06e9d6df4e031dbeb2eff89864445ffd968c133645f302627bb')
    orig={int(t['SRT']):ids(t['карточки']) for t in trace}
    require(set(orig)==set(range(1,2325)) and len(cards)==89)
    require(invert(orig)=={int(t['карточка']):ids(t['SRT']) for t in cards if t['SRT']!='-'})
    rows=table(Path(__file__).with_name('segments.tsv'))
    add=expand(rows)
    rev=invert(add)
    validate(add,rev)
    merged={n:cs|add.get(n,set()) for n,cs in orig.items()}
    print('SRT',len(orig),'cards',len(cards),'original without direct',sum(not x for x in orig.values()))
    print('309..584',len(rows),'segments',len(add),'rows')
    print('old without direct',sum(not orig[n] for n in add),'with new direct',sum(not orig[n] and bool(add[n]) for n in add))
    print('retained without direct',[(r['от'],r['до']) for r in rows if r['карточки']=='-'])
    print('additional pairs',sum(len(add[n]-orig[n]) for n in add))
    print('outside unchanged',sum(merged[n]==orig[n] for n in orig if n not in add))
    print('card, original total, added, total on copy')
    before,after=invert(orig),invert(merged)
    for c in range(31,43):
        print(c,len(before[c]),len(after[c]-before[c]),len(after[c]))
    for k in range(len(rows)):negative(lambda:expand(rows[:k]+rows[k+1:]))
    for k in (402,431,518):
        x={n:s.copy() for n,s in add.items()}
        x[k].remove(34)
        negative(lambda:validate(x,rev))
        negative(lambda:validate(x,invert(x)))
    bad={n:s.copy() for n,s in add.items()}
    bad[480].add(34)
    negative(lambda:validate(bad,invert(bad)))
    print('detected',len(rows),'segment omissions + 6 missing links + 1 false link')
    print('episode 20 context 426..441; frame 74919 stays at 437 only')
    for c in sorted(rev):
        nums=sorted(rev[c]-before[c])
        print('delta',c,','.join(str(n) for n in nums) or '-')

if __name__=='__main__': run(Path(sys.argv[1]))

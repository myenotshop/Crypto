"""Compare exact cue-card pairs using a second decoder and all earlier layers."""
from pathlib import Path
import re
from collections import defaultdict,Counter
root=Path(__file__).resolve().parent
def require(v):
    if not v: raise ValueError('invalid comparison input')
def parse(s):
    vals=[]
    for block in s.replace(' ','').replace('–','-').split(','):
        if block in ('—','-'):continue
        a,_,b=block.partition('-')
        vals.extend(range(int(a),int(b or a)+1))
    require(len(vals)==len(set(vals)))
    return set(vals)
def load(f):
    with (root/f).open() as fd:
        next(fd)
        return [row.rstrip().split('\t') for row in fd]
r=load('../school99/reverse.tsv')
s=load('addresses.tsv')
old=defaultdict(set)
primary=set()
all101=set()
bycard=defaultdict(set)
context=set()
for i,(a,b) in enumerate(zip(r,s,strict=True),1):
    require(a[:4]==b[:4] and int(a[0])==i)
    primary.update((i,k) for k in parse(a[5]))
    old[i]=parse(a[5])|parse(a[9])
    all101.update((i,k) for k in parse(b[4])|parse(b[5]))
    context.update((i,k) for k in parse(b[5]))
for j,t,_ in load('../school99/supplement.tsv'):old[int(j)]|=parse(t)
for line in (root/'../school99/context.txt').read_text().splitlines():
    nums,cards,*_=line.split('|')
    for j in parse(nums):old[j]|=parse(cards)
for name in ['routes.txt','focus.txt']:
    for line in (root/name).read_text().splitlines():
        start,*roles=line.split('|')
        for ix,role in enumerate(roles):
            for block in role.split():
                if block=='-':continue
                ids,times=map(parse,block.split(':'))
                for j in times:
                    for k in ids:bycard[k,j].add(ix)
require({(j,k) for k,j in bycard}==all101 and all(len(x)==1 for x in bycard.values()))
require({(j,k) for (k,j),x in bycard.items() if x=={1}}==context)
previous={(j,k) for j,v in old.items() for k in v}
def describe(x):
    return (len(x),len({i for i,k in x}),len({k for i,k in x}))
print('unique cue-card pairs / cues / cards')
for name,x in [('primary 99',primary),('expanded 99 including broad topics',previous),('reading 101',all101-context),('context 101',context),('together 101',all101),('101 outside expanded 99',all101-previous),('reading outside expanded 99',all101-context-previous),('context outside expanded 99',context-previous),('union',previous|all101)]:
    print(name,*describe(x))
def runs(values):
    groups=[]
    for n in sorted(values):
        if groups and groups[-1][1]+1==n:groups[-1][1]=n
        else:groups.append([n,n])
    return ', '.join(str(a) if a==b else f'{a}–{b}' for a,b in groups) or '—'
evidence=['карточка\tчтение_101_вне_расширенного_99\tконтекст_101_вне_расширенного_99']
for k in sorted({k for i,k in all101}):
    add={j for j,w in all101-context-previous if w==k}
    ctx={j for j,w in context-previous if w==k}
    evidence.append(f'{k}\t{runs(add)}\t{runs(ctx)}')
v='\n'.join(evidence)+'\n'
if __name__=='__main__':
    import sys
    p=root/'added.tsv'
    if sys.argv[1:]==['build']:p.write_text(v)
    require(p.read_text()==v)

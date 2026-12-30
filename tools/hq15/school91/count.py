"""Contrast two hypotheses on signs, without market data or student keys."""
from itertools import product
from collections import Counter

def count(bars,levels=None):
    if levels is None: levels=[0]*len(bars)
    if len(levels)!=len(bars): raise ValueError('levels')
    return ''.join('C' if c>l else 'R' for (o,c),l in zip(bars,levels) if max(o,c)>l)
def check(ok):
    if not ok: raise ValueError('counterexample')
def main():
    # Negative/zero/positive are relative to the fixed level in the target direction.
    # Nonzero width bodies only. Adjacent same-side prices need not be equal.
    counts=Counter()
    pauses=Counter()
    for n in range(3,9):
        for path in product((-1,0,1),repeat=n+1):
            if path[0]>0:continue
            bars=list(zip(path,path[1:]))
            word=count(bars)
            if len(word)!=3:continue
            check(word in ('CCC','CCR','CRC'))
            counts[word]+=1
            qual=[j for j,(o,c) in enumerate(bars) if max(o,c)>0]
            for i,(j,k) in enumerate(zip(qual,qual[1:])):
                if k>j+1:
                    check(word[i]=="R")
                    pauses[word]+=1
    print('side sequences with exactly three qualifying bars, lengths 3..8',dict(sorted(counts.items())))
    check(set(counts)=={'CCC','CCR','CRC'})
    check(set(pauses)=={"CRC"})
    print("with internal pause",dict(pauses))
    for desc,bars,levels,want in [
        ('pause',[(-2,1),(1,-2),(-2,-1),(-1,1)],None,'CRC'),
        ('equality',[(-2,0),(0,-2),(-2,1),(1,0),(0,2)],None,'CRC'),
        ('starts beyond',[(1,-1),(-1,1),(1,-1)],None,'RCR'),
        ('gap',[(-1,1),(1,-1),(1,-1)],None,'CRR'),
        ('level changed',[(-1,1),(1,-1),(-1,-3)],[0,0,-2],'CRR'),
        ('omitted first crossing',[(-2,1),(1,-1),(-1,1),(1,-1)],None,'CRCR')]:
        check(all(o!=c for o,c in bars))
        v=count(bars,levels)
        check(v==want)
        print(desc,v)
    check(v[1:]=='RCR')
    print('PASS. C closes beyond, R returns. Logical controls, no lesson or student score.')
if __name__=='__main__':main()

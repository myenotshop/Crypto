"""Offline finite hypothesis selection on teaching cards. No held-out examples here."""
from itertools import product
import json, hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
# S = wick only, X = exits by body, B = body beyond, R = returning
# body, P = interruption. X/B/R are structural relations, not exact prices.
CARDS=[
 ('SSS','wait','1576-1581'),
 ('X','wait','1582-1586'),
 ('XB','wait','1638-1640'),
 ('XBB','event','1587-1589,2156-2159'),
 ('XBR','event','1491-1496'),
 ('XBR','event','2164-2171'),
 ('XPXB','event','2084-2091'),
]
# Last card encodes one of the possible configurations, not a reconstruction.
# Exclude rules claiming that the body must be wholly over or must close over.
def apply(seq,rule):
    unit,n,reset=rule
    count=0
    for item in seq:
        if item in unit:count+=1
        elif reset:count=0
        if count==n:return 'event'
    return 'wait'

def train():
    pool=list(product(['SXBR','XB','B','XBR'],range(1,6),[True,False]))
    sizes=[len(pool)]
    for seq,y,_ in CARDS:
        pool=[r for r in pool if apply(seq,r)==y]
        sizes.append(len(pool))
    if len(pool)!=1:raise ValueError('rule not identified')
    # Separate the counter-trend count from the break count.
    options=list(product(range(1,6),[True,False],['with','against']))
    trace=[len(options)]
    for seq,target in [('AA',False),('AAA',True),('AWA'+'A',True),('WWW',False)]:
        options=[r for r in options if (apply(seq,('A' if r[2]=='against' else 'W',*r[:2]))=='event')==target]
        trace.append(len(options))
    if len(options)!=1:raise ValueError('pullback')
    return dict(hypothesis=pool[0],trace=sizes,counter=options[0],counter_trace=trace,
        counter_cues=['1410-1426','2116-2125'],cards=CARDS,
        scope='L1 practice only. A surviving hypothesis is not a universal author rule.',
        abstain_on=['unresolved_return','pause_duration','gap','tie','overlap','unknown_direction'],
        dependencies={p:hashlib.sha256((HERE.parent/p).read_bytes()).hexdigest() for p in
            ['training34/structure.py','training34/practice_copy/memory.json','training/reference/enot.py',
             'training35/local_points.py','training35/practice_copy/memory.json','gaps52/gaps.py','gaps52/lesson.py']})
if __name__=='__main__':
    print(json.dumps(train(),indent=2))

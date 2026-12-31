import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from concept import infer
from boundary import inspect
from itertools import permutations
examples=[
('AMD',['0~1','1~2'],1),('AUD',['0>1','1>2'],2),('DVA',['0>1','1>2'],3),
('WGBH',['0:2','1:2','2/3'],4),('WGRP',['0:2','1:2','2/3'],5),
('ABUDRVG',['0:1','3:4','6:1','6:4','1+2','4+5','2>3'],6)]
for nodes,edges,k in examples:
    for order in permutations(range(len(nodes))):
        links=[str(order[int(a)])+r+str(order[int(b)]) for a,r,b in reversed(edges)]
        new=''.join(nodes[order.index(i)] for i in range(len(nodes)))
        assert infer([new,links])['term']==k
    for i in range(len(edges)):
        assert infer([nodes,edges[:i]+edges[i+1:]])['term']!=k
for sep in ('?','!'):
    assert not infer([nodes,edges[:4]+['1'+sep+'2']+edges[5:]])['term']
prefix=[[0,8,10,7,9],[900,9,11,8,11]]
for c in (7,9,15):
    row=[1800,11,16,6,c]
    assert inspect((prefix+[row])[:2])==inspect(prefix)
    assert inspect(prefix+[row])['trend'] is None
for row in ([2700,11,16,6,8],[900,11,16,6,8],[1800,11,16,6,5]):
    try:inspect(prefix+[row])
    except ValueError:pass
    else:raise AssertionError(row)
print('reordering, premise removal, ambiguous causality, timestamps and range: OK')

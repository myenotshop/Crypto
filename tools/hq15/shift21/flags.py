"""Local test of which four unknown comparisons decide the split on the suffix variant."""
import runpy,sys,io,contextlib
from collections import Counter
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    e=runpy.run_path(str(Path(__file__).resolve().with_name('layout.py')))
a=e['bound']
b=e['boundary']
assert b-a==44 and [e['weights'].get(a+j,0) for j in range(36,48)]==[0]*8+[2,0,0,0]
shots=e['shots']
result=Counter()
for mask in range(4096):
    assert e['winner'](a,mask,False)==b
    keep=e['winner'](a,mask,True)==b
    assert keep==(mask>>8==1)
    result[keep]+=1
print('clear suffix at cue 1934, unchanged split at 44 iff flags from offsets 44..47 are 1000 in shot order')
print('local combinations (not probabilities)',dict(result))
for i in range(44,48):
    test=256^(1<<(i-36))
    assert e['winner'](a,test,True)!=b
    print('offset',i,'frame',shots[a+i]['i'],'ms',round(shots[a+i]['t']*1000),'counterexample if flipped to',1-int(i==44),
          'new split',e['winner'](a,test,True)-a)
print('Only for terminal punctuation edit, fixed picks and rounded times. Not a request to generate or change frames.')

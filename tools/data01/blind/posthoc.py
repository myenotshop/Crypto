import blind_test as B
from blind_test import *
import collections
def run(title):
    N.clear();BAD.clear()
    for f in(candles_tests,lookahead,funding_tests):f()
    print(title,sum(v for k,v in N.items() if k!='rules-silent'),{k:len(v) for k,v in BAD.items()});return dict(BAD)
b=run('as is');print('non-"outside" in random:',sum("'outside'" not in str(x) for x in b['random']))
oc,op=C.complete,C.payments
C.complete=lambda raw,f,a,e,*r,**k:oc([x for x in raw if x[0]<e],f,a,e,*r,**k)
C.payments=lambda raw,a,e,l=None:op([x for x in raw if not(isinstance(x[0],float)and x[0]!=x[0]) and (x[0]+H//2)//H*H<e],a,e,l)
b=run('caller cuts at window end')
for k in b:
    print(k,collections.Counter(str(x[5:7]) if len(x)>6 else '' for x in b[k]).most_common(5));
    for x in b[k][:5]:print('  ',str(x)[:300])
C.payments=op
P=lambda l:[[h*H,s,.0001] for h,s in l]
print('F2b listed 10h, lost 12h (4h step), first 16h (8h)',call(op,P([(16,8)]),0,D,10*H))

import sys,json
sys.path[:0]=['repo/tools/hq15/practice80','exam']
import hold,safehold,independent80
r=[[i*900,3,4,2,3] for i in range(30)]
q={'вопрос':'график','начало':0}
one={'вопрос':'1'}
def run(m,t):return m.calculate(r,t,{})
w={'ждать':'направление'}
assert run(hold,one)==w
run(hold,q)
assert 'точки' in run(hold,one)
run(hold,one).pop('точки')
for t in (q,one,one,q,q,one):assert run(safehold,t)==w
print("old changes next answer, fixed retains wait in both orders")

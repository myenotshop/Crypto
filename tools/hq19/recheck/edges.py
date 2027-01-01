import probe as p,sys,json,collections,subprocess
sys.path[:0]=['vault/copy/practice'+k for k in ('82','75','74/move','73')]
import mover77
# Only bodies reach the Line API. A wick alone leaves both o and c inside.
cases=[([(0,1),(0,2),(1,-2)],2),([(1,-2),(-2,-1),(2,3),(0,1)],3),([(1,2),(2,1),(-3,0),(0,-1),(-1,1)],4),([(1,1),(-2,0),(0,-2),(-1,2),(1,0)],None),([(-1,1),(-3,1),(1,0),(1,2)],2)]
n=0
for s in [-1,1]:
 for unit in [1,10,100,1000]:
  for seq,want in cases:
   line=mover77.Line(10000,0,0,s)
   got=[j for j,(o,c) in enumerate(seq) if line.feed(j,10000+s*unit*o,10000+s*unit*c)]
   assert got==([] if want is None else [want])
   n+=1
print('mirrored body sequences',n)
tails=[p.load(p.folder/x.split()[0])[2664:] for x in (p.D/'input.log').read_text().splitlines()]
js="""const fs=require('fs'), swing=require('./vault/screener/core/lesson1.js').swings;
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0)).map(a=>swing(a).map(x=>[x.k,x.high]))))"""
def mirror(r):return [[t,-o,-l,-h,-c] for t,o,h,l,c in r]
def check(tails):
 got=json.loads(subprocess.check_output(['node','-e',js],input=json.dumps(tails).encode()))
 c=collections.Counter()
 for r,a in zip(tails,got,strict=True):
  want=[]
  for i in range(1,len(r)-1):
   w=r[i-1:i+2]
   for j,f in [(2,max),(3,min)]:
    v=[x[j] for x in w]
    if v[1]==f(v) and v.count(v[1])==1:want.append([i,j==2])
  assert want==a
  c.update('High' if high else 'Low' for _,high in a)
 print(len(tails),'windows',sum(len(r)-2 for r in tails),'centers',c)
check(tails);check(list(map(mirror,tails)))

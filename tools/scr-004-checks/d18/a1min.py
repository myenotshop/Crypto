# спорные минуты модели M1 (перенос execution.js) против порядка отдельных сделок. ETH лонг, T=14:00, срок входа до 17:30, окно до 18:00
import pickle,collections,itertools,bisect
from fractions import Fraction as Fr
P=pickle.load(open('fut-trades.pkl','rb')); W=P['W']; C=P['C']; T0=W[0][0]//60000*60000; I=lambda s:round(float(s)*100)
B=[[I(C[840+i][j]) for j in(1,2,3,4)] for i in range(240)]; tr=[[] for _ in range(240)]
for t,p,q,b,i in W: tr[(t-T0)//60000].append(p)
assert all([x[0],max(x),min(x),x[-1]]==y for x,y in zip(tr,B)); print('минут окна',len(B),'сделок',len(W),'OHLC из сделок = M1: 240; повторное время у соседних сделок:',sum(a[0]==b[0] for a,b in zip(W,W[1:])))
hm=lambda i:'%02d:%02d'%divmod(840+i,60)
def model(E,SL,TP,H,X=210):
    left=0;R=Fr(0);ev=[];r=E-SL
    def ex(i,k,p,part):
        nonlocal left,R; ev.append((i,k)); left-=part; R+=part*(p-E)/r
    for i in range(1,240):
        if not left and i>=X: return 'miss',None,ev
        o,h,l,c=B[i]; jt=False
        if not left:
            if l>E: continue
            if o<=SL: return 'unclear:gap',None,ev+[(i,'gap')]
            left=Fr(1); ev.append((i,'entry')); jt=o>E
        if o<=SL: ex(i,'stop',o,left); return 'done',R,ev
        part=lambda:left==1 and H is not None
        if not jt:
            if part() and o>=H: ex(i,'half',H,Fr(1,2))
            if o>=TP: ex(i,'target',TP,left); return 'done',R,ev
        s=l<=SL
        if h>=(H if part() else TP) and (jt or s): return 'unclear:'+('вход' if jt and not s else 'стоп и цель' if not jt else 'вход+стоп+цель'),None,ev+[(i,'order')]
        if s: ex(i,'stop',SL,left); return 'done',R,ev
        if part() and h>=H: ex(i,'half',H,Fr(1,2))
        if h>=TP: ex(i,'target',TP,left); return 'done',R,ev
        if i==239: ex(i,'time',c,left); return 'done',R,ev
def ticks(E,SL,TP,H,X=210):
    left=0;R=Fr(0);ev=[];r=E-SL
    def ex(i,k,p,part):
        nonlocal left,R; ev.append((i,k)); left-=part; R+=part*(p-E)/r
    for i in range(1,240):
        if not left and i>=X: return 'miss',None,ev
        if not left and B[i][2]>E: continue
        for n,p in enumerate(tr[i]):
            if not left:
                if p>E: continue
                if p<=SL: return 'gap',None,ev+[(i,'gap')]
                left=Fr(1); ev.append((i,'entry')); continue
            if p<=SL: ex(i,'stop',p if n==0 else SL,left); return 'done',R,ev
            if left==1 and H is not None and p>=H: ex(i,'half',H,Fr(1,2))
            if p>=TP: ex(i,'target',TP,left); return 'done',R,ev
        if i==239 and left: ex(i,'time',tr[i][-1],left); return 'done',R,ev
def show(p): return tuple(x/100 if x is not None else None for x in p)
def run(name,plans,verbose):
    c=collections.Counter(); mins=collections.defaultdict(collections.Counter); dis=[]
    for p in plans:
        m,t=model(*p),ticks(*p); c['планов']+=1; c[m[0]]+=1
        if m[0].startswith('unclear'):
            i=m[2][-1][0]; res=t[0]+(':'+t[2][-1][1] if t[0]=='done' else ''); c['спорный → '+('решён' if t[0]=='done' else 'не решён')]+=1; mins[i][res+(' %+.2fR'%float(t[1]) if verbose and t[1] is not None else '')]+=1
            if verbose: print('  спорный',show(p),hm(i),m[0],'→',t[0],None if t[1] is None else '%.4fR'%float(t[1]),[(hm(a),k) for a,k in t[2]])
        elif (m[0],m[1],m[2])!=(t[0],t[1],t[2]): dis.append((show(p),m,t))
        else: c['однозначный: сделки дали то же']+=1
    print(name,dict(c),'| однозначных с другим итогом',len(dis),dis[:2]); print('   спорные минуты UTC:',{hm(i):dict(v) for i,v in sorted(mins.items())} if len(mins)<25 else (len(mins),[(hm(i),sum(v.values())) for i,v in sorted(mins.items(),key=lambda x:-sum(x[1].values()))[:12]]))
z=[(250940,'верх'),(250861,'середина'),(250781,'низ')]
nat=[]
for (E,_),SL in itertools.product(z,(248665,248664,250780)):
    if SL>=E: continue
    r=E-SL
    for TP in sorted({E+r,E+3*r//2,E+2*r,E+3*r,252785}):
        if TP<=E: continue
        for H in (None,E+(TP-E)//2): nat.append((E,SL,TP,H))
print('закрытие 13:59',I(C[839][4])/100,'| мин/макс окна',min(x[2] for x in B)/100,max(x[1] for x in B)/100,'| первое касание верха/середины/низа зоны после 14:01:',[next((hm(i) for i in range(1,240) if B[i][2]<=E),None) for E,_ in z])
run('ЕСТЕСТВЕННЫЕ ПЛАНЫ A1',nat,True)
top=I(C[839][4]); lo=min(x[2] for x in B); g=[]
for E in range(lo//50*50,top+1,50):
    for r in(200,300,500,800,1200,2000):
        for k in(2,3,4,6):
            TP=E+r*k//2
            for H in(None,E+(TP-E)//2): g.append((E,E-r,TP,H))
run('СЕТКА ПЛАНОВ',g,False)

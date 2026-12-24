# второй способ: первые пересечения уровней по всему ряду (не по минутам), плюс одинаковые мс и повтор по aggTrades
import pickle,collections,itertools,sys,zipfile,io,datetime as dt
from fractions import Fraction as Fr
from functools import lru_cache
P=pickle.load(open('fut-trades.pkl','rb')); W=P['W']; C=P['C']; T0=W[0][0]//60000*60000
if sys.argv[1]=='agg':
    z=zipfile.ZipFile('../oi/zip/ETHUSDT-aggTrades-2025-05-18.zip'); W=[]
    for l in io.TextIOWrapper(z.open(z.namelist()[0]),newline=''):
        x=l.split(',')
        if x[0].isdigit() and T0<=int(x[5])<T0+14400000: W.append((int(x[5]),round(float(x[1])*100)))
t=[w[0] for w in W]; p=[w[1] for w in W]; n=len(p); K=512
lo=[min(p[i:i+K]) for i in range(0,n,K)]; hi=[max(p[i:i+K]) for i in range(0,n,K)]
s1=next(i for i in range(n) if t[i]>=T0+60000); X=next(i for i in range(n) if t[i]>=T0+210*60000)
@lru_cache(None)
def dn(a,v):
    b=a//K
    for j in range(a,min(n,(b+1)*K)):
        if p[j]<=v: return j
    for b in range(b+1,len(lo)):
        if lo[b]<=v: return next(j for j in range(b*K,min(n,b*K+K)) if p[j]<=v)
    return n
@lru_cache(None)
def up(a,v):
    b=a//K
    for j in range(a,min(n,(b+1)*K)):
        if p[j]>=v: return j
    for b in range(b+1,len(hi)):
        if hi[b]>=v: return next(j for j in range(b*K,min(n,b*K+K)) if p[j]>=v)
    return n
first=lambda j:j==0 or t[j]//60000!=t[j-1]//60000
def two(E,SL,TP,H):
    e=dn(s1,E)
    if e>=X: return 'miss',None,None
    if p[e]<=SL: return 'gap',None,None
    r=E-SL; st=dn(e+1,SL); tp=up(e+1,TP); hf=up(e+1,H) if H is not None else n
    px=lambda j:p[j] if first(j) else SL
    pts=[e,min(st,tp,hf)]; R=Fr(0); left=Fr(1)
    if hf<n and hf<st and hf<=tp: R+=Fr(1,2)*(H-E)/r; left=Fr(1,2); pts.append(min(st,tp))
    if st==tp==n: return 'done',R+left*(p[-1]-E)/r,None
    R+=left*((px(st) if st<tp else TP)-E)/r
    d=[t[b]-t[a] for a,b in zip(pts,pts[1:]) if b<n and b!=a]; return 'done',R,min(d) if d else None
import importlib.util,contextlib
src=open('code/a1min.py',encoding='utf8').read().split("z=[(250940")[0]; ns={}
with contextlib.redirect_stdout(io.StringIO()): exec(src,ns)
I=ns['I'];B=ns['B'];top=I(C[839][4]);low=min(x[2] for x in B)
nat=[]
for E,SL in itertools.product((250940,250861,250781),(248665,248664,250780)):
    r=E-SL
    for TP in sorted({E+r,E+3*r//2,E+2*r,E+3*r,252785}):
        for H in(None,E+(TP-E)//2):
            if TP>E and (H is None or E<H<TP): nat.append((E,SL,TP,H))
g=[(E,E-r,E+r*k//2,H) for E in range(low//50*50,top+1,50) for r in(200,300,500,800,1200,2000) for k in(2,3,4,6) for H in(None,E+(r*k//2)//2)]
for nm,pl in(('план за свипом',[x for x in nat if x[1]<250000]),('план со стопом под зоной M15',[x for x in nat if x[1]>250000]),('сетка',g)):
    c=collections.Counter();mn=[]
    for x in pl:
        m=ns['model'](*x);w=two(*x);c['планов']+=1;amb=m[0].startswith('unclear');c['спорных']+=amb;c[m[0].split(':')[0]]+=1
        if amb:
            c['спорных решено']+=w[0]=='done'
            if w[1] is not None: c['спорные: плюс' if w[1]>0 else 'спорные: ноль' if w[1]==0 else 'спорные: минус']+=1
            if w[2] is not None: mn.append(w[2]); c['спорных с событиями в одной мс']+=w[2]==0
        if sys.argv[1]!='agg':
            k=ns['ticks'](*x);c['второй способ = первый']+=(k[0],k[1])==(w[0],w[1])
        else: c['по aggTrades']+=1; ns.setdefault('A',{})[x]=(w[0],w[1])
        if not amb: c['однозначные совпали с моделью']+=(m[0],m[1])==(w[0],w[1])
    mn.sort(); print(sys.argv[1],nm,dict(c),'| мин. разрыв решающих событий, мс',mn[:3],'медиана',mn[len(mn)//2] if mn else None)
import hashlib
print(sys.argv[1],'подпись исходов',hashlib.sha256(repr([two(*x)[:2] for x in nat+g]).encode()).hexdigest()[:16])
if sys.argv[1]=='trades':
    a=T0+207*60000; f=lambda j:dt.datetime.fromtimestamp(t[j]/1000,dt.timezone.utc).strftime('%H:%M:%S.%f')[:-3]
    j=next(i for i in range(n) if t[i]>=a); print('17:27: O,H,L,C',[x/100 for x in B[207]],'сделок',sum(a<=y<a+60000 for y in t))
    e=dn(s1,250940); m=min(range(j,next(i for i in range(j,n) if t[i]>=a+60000)),key=lambda i:p[i]); print('касание 2509.40',f(e),'низ зоны',f(dn(s1,250781)),'минимум',p[m]/100,f(m),'возврат выше 2509.40',f(up(m,250941)),'2527.85',f(up(e,252785)))

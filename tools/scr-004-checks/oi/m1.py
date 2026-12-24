import sys,csv,io,zipfile,hashlib
from decimal import Decimal as D
S,way=sys.argv[1:3]; T=1747589400000; A=T-3600000; p=S+'/oi/zip/ETHUSDT-aggTrades-2025-05-18.zip'
assert hashlib.sha256(open(p,'rb').read()).hexdigest()==open(p+'.CHECKSUM').read().split()[0]
def rd(p): z=zipfile.ZipFile(p); return io.TextIOWrapper(z.open(z.namelist()[0]),newline='')
r=rd(p); next(r); out=[]
if way=='int':      # целые числа, накопление по минутам
    M=[[None,0,1<<60,0,0,0,0,0] for _ in range(60)]
    for line in r:
        x=line.split(','); t=int(x[5])
        if t<A: continue
        if t>=T: break
        P=int(x[1].replace('.','').ljust(0)) if '.' in x[1] and len(x[1].split('.')[1])==2 else round(float(x[1])*100); V=round(float(x[2])*1000); m=M[(t-A)//60000]
        if m[0] is None: m[0]=P
        m[1]=max(m[1],P); m[2]=min(m[2],P); m[3]=P; k=5 if 'rue' in x[6] else 4; m[k]+=P*V; m[k+2]+=V
    q=lambda v,n: f'{v//10**n}.{v%10**n:0{n}d}'
    out=[','.join([str(A+i*60000)]+[q(v,2) for v in m[:4]]+[q(m[4],5),q(m[5],5),q(m[6],3),q(m[7],3)]) for i,m in enumerate(M)]
else:               # Decimal, сначала отбор строк, потом расчёт каждой минуты отдельно
    R=[x for x in csv.reader(r) if A<=int(x[5])<T]; R.sort(key=lambda x:int(x[0]))
    for i in range(60):
        g=[x for x in R if (int(x[5])-A)//60000==i]; pr=[D(x[1]) for x in g]; b=[x for x in g if x[6].strip().lower()=='false']; s=[x for x in g if x[6].strip().lower()=='true']; assert len(b)+len(s)==len(g)
        f=lambda y:sum((D(x[1])*D(x[2]) for x in y),D(0)); v=lambda y:sum((D(x[2]) for x in y),D(0))
        out.append(','.join([str(A+i*60000)]+[f'{z:.2f}' for z in(pr[0],max(pr),min(pr),pr[-1])]+[f'{f(b):.5f}',f'{f(s):.5f}',f'{v(b):.3f}',f'{v(s):.3f}']))
txt='\n'.join(out)+'\n'; print(way,'sha',hashlib.sha256(txt.encode()).hexdigest(),'строк',len(out)); open(f'{S}/oi/eth-m1-{way}.csv','w',encoding='utf8',newline='\n').write(txt)

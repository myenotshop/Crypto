# второй расчёт: Decimal, базовые единицы для дельты -> знак; группы, OI, глубина, исходы
import json,csv,io,zipfile,os; from decimal import Decimal as D; from datetime import datetime,timedelta
E=json.load(open('calc.json'));Z={}
def R(k,s):
    if (k,s) not in Z:
        p=f'zip/{k}-{s}.zip'
        if os.path.exists(p):
            z=zipfile.ZipFile(p); Z[k,s]=list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
        else: Z[k,s]=None
    return Z[k,s]
n=dict(g=0,oi=0,db=0,y=0,sd=0,pre=0);N=len(E);b0=datetime(2026,12,21);lab=lambda t:b0+timedelta(milliseconds=t-1797811200000)
assert lab(E[0]['T']).day==21
for e in E:
    s=e['s'];i=int((lab(e['T'])-b0).total_seconds())//60;k=[x for x in R('fut',s) if x[0].isdigit()];Q=lambda k,a,b,j:sum(D(x[j]) for x in k[a:b])
    d=2*Q(k,i-5,i,10)/Q(k,i-5,i,7)-1;c=(D(k[i-1][4])/D(k[i-6][4])-1)*100
    v=sorted((max(D(x[2]) for x in k[j:j+5])-min(D(x[3]) for x in k[j:j+5]))/D(k[j][1])*100 for j in range(i-65,i-5,5));m=(v[5]+v[6])/2;q=m/4
    g=('A' if c>=-q else 'B') if d<=D('-.1') else ('C' if c<=q else 'D') if d>=D('.1') else 'E';n['g']+=g==e['g']
    h=k[i-65:i-5];L=min(D(x[3]) for x in h);n['pre']+=abs(float((D(k[i-6][4])-L)/(max(D(x[2]) for x in h)-L))-e['pre'])<1e-9
    o={x[0][:16]:D(x[2]) for x in R('oi',s)[1:]};f=lambda t:t.strftime('%Y-%m-%d %H:%M');T=lab(e['T']);a,b=o.get(f(T-timedelta(minutes=10))),o.get(f(T-timedelta(minutes=5)));n['oi']+=(e['oi'] is None)==(a is None or b is None) and (e['oi'] is None or abs(float((b/a-1)*100)-e['oi'])<1e-9)
    w=[(x[0],D(x[2])) for x in R('depth',s)[1:] if D(x[1])==-1];g2=lambda t:max((y for y in w if y[0]<t.strftime('%Y-%m-%d %H:%M:%S')),default=None);a,b=g2(T-timedelta(minutes=5)),g2(T);n['db']+=e['db'] is not None and abs(float((b[1]/a[1]-1)*100)-e['db'])<1e-9
    n['y']+=all((e['y'][str(z)] is None and i+z>1440) or (i+z<=1440 and abs(float((D(k[i+z-1][4])/D(k[i-1][4])-1)*100)-e['y'][str(z)])<1e-9) for z in(30,60))
    p=R('spot',s);p=p and [x for x in p if x[0].isdigit()];n['sd']+=(e['sd'] is None and not p) or (p and abs(float(2*Q(p,i-5,i,10)/Q(p,i-5,i,7)-1)-e['sd'])<1e-9)
print('второй расчёт совпал из',N,{k:int(v) for k,v in n.items()})

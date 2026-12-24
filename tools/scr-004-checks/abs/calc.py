import json,csv,io,zipfile,pathlib,sys,glob,statistics as st,collections,datetime as dt,random
Ce=json.load(open('../early/one.json'))['Ce'];SY=sorted({s for s,_ in Ce});M=60000
ts=lambda x:int(dt.datetime.fromisoformat(x).replace(tzinfo=dt.timezone.utc).timestamp()*1000);u=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%H:%M')
def rd(k,s):
    p=pathlib.Path(f'zip/{k}-{s}.zip')
    if not p.exists(): return None
    z=zipfile.ZipFile(p); return list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))
def kl(k,s):
    r=rd(k,s)
    if r is None: return None
    U=1000 if k=='spot' else 1; d={int(x[0])//U:[float(x[i]) for i in(1,2,3,4,7,10)] for x in r if x[0].isdigit()}; assert len(d)==1440,(k,s,len(d)); return d
F={s:kl('fut',s) for s in SY};P={s:kl('spot',s) for s in SY}
def bl(d,T,n=5):
    b=[d.get(T-i*M) for i in range(n,0,-1)]
    if None in b: return None
    q=sum(x[4] for x in b); return dict(o=b[0][0],h=max(x[1] for x in b),l=min(x[2] for x in b),c=b[-1][3],q=q,d=(2*sum(x[5] for x in b)-q)/q if q else None,D=2*sum(x[5] for x in b)-q)
OI={s:{ts(x[0])//M*M:(ts(x[0]),float(x[2])) for x in rd('oi',s)[1:]} for s in SY}
DP={}
for s in SY:
    d=collections.defaultdict(dict)
    for x in rd('depth',s)[1:]: d[ts(x[0])][float(x[1])]=float(x[2])
    DP[s]=sorted(d.items())
def snap(s,t):
    b=None
    for a,v in DP[s]:
        if a<t: b=(a,v)
        else: break
    return b if b and t-b[0]<=90000 else None
rows={}
for p in glob.glob(sys.argv[1]+'/*.ndjson'):
    for l in open(p,encoding='utf8'):
        r=json.loads(l)
        if r['kind']=='ok':
            for w in r['rows']: rows.setdefault((w[0],r['T']),w)
C=lambda s,T,m:None if F[s].get(T+(m-1)*M) is None else 100*(F[s][T+(m-1)*M][3]/F[s][T-M][3]-1)
def grp(d,c,m,x=.1,h=.25):
    if d<=-x: return 'A' if c>=-h*m else 'B'
    if d>=x: return 'C' if c<=h*m else 'D'
    return 'E'
E=[];okq=okp=0
for s,T in Ce:
    f=bl(F[s],T);w=rows[s,T];okq+=abs(f['q']-float(w[2]))<=1e-6*f['q'];okp+=[f['o'],f['h'],f['l'],f['c']]==[float(w[i]) for i in(9,10,11,12)]
    pv=[bl(F[s],T-5*M*i) for i in range(1,13)];m=st.median(100*(x['h']-x['l'])/x['o'] for x in pv);c0=F[s][T-6*M][3];c=100*(f['c']/c0-1);H=max(x['h'] for x in pv);L=min(x['l'] for x in pv)
    sp=bl(P[s],T) if P[s] else None; oa,ob=OI[s].get(T-10*M),OI[s].get(T-5*M); oi=100*(ob[1]/oa[1]-1) if oa and ob and ob[0]<T else None
    a,b=snap(s,T-5*M),snap(s,T); db,da=[(100*(b[1][z]/a[1][z]-1) if a and b and a[1].get(z) else None) for z in(-1.0,1.0)]
    y={k:C(s,T,k) for k in(30,60)}; bg={k:None if y[k] is None else y[k]-st.median(C(z,T,k) for z in SY if z!=s) for k in y}
    E.append(dict(s=s,T=T,d=f['d'],D=f['D'],c=c,m=m,g=grp(f['d'],c,m),pre=(c0-L)/(H-L),sd=sp and sp['d'],sD=sp and sp['D'],oi=oi,db=db,da=da,sell=(f['q']-f['D'])/2/f['c']/b[1][-1.0] if b else None,y=y,bg=bg,g1=grp(f['d'],c,m,.05),g2=grp(f['d'],c,m,.2),g3=grp(f['d'],c,m,.1,0),g4=grp(f['d'],c,m,.1,.5)))
json.dump(E,open('calc.json','w'))
print('эпизодов',len(E),'| M5 USD-M = срезу: оборот',okq,'OHLC',okp,'| спот есть',sum(e['sd'] is not None for e in E),'OI есть',sum(e['oi'] is not None for e in E),'глубина',sum(e['db'] is not None for e in E),'| исход 30',sum(e['y'][30] is not None for e in E),'60',sum(e['y'][60] is not None for e in E))
md=lambda v:'—' if not v else '%+.3f'%st.median(v)
def line(n,X):
    r=[len(X),len({e['s'] for e in X}),len({e['T'] for e in X})]
    for k in(30,60): v=[e['y'][k] for e in X if e['y'][k] is not None];w=[e['bg'][k] for e in X if e['bg'][k] is not None]; r+=[f'{k}м n{len(v)} мед {md(v)} плюс {sum(x>0 for x in v)} минус фон {md(w)} выше фона {sum(x>0 for x in w)}']
    print(n,*r,'| OI мед',md([e['oi'] for e in X if e['oi'] is not None]),'OI+',sum((e['oi'] or 0)>0 for e in X),'| спот-дельта<0',sum(e['sd'] is not None and e['sd']<0 for e in X),'из',sum(e['sd'] is not None for e in X),'| bid не убыл',sum(e['db'] is not None and e['db']>=0 for e in X),'внизу ДО',sum(e['pre']<=.25 for e in X))
for g in 'ABCDE': line(g,[e for e in E if e['g']==g])
line('все',E); line('продажи d<=-.1',[e for e in E if e['g'] in'AB'])
line('A+спот не продаёт',[e for e in E if e['g']=='A' and (e['sd'] or -1)>=-.1]); line('A+bid не убыл',[e for e in E if e['g']=='A' and (e['db'] or -1)>=0]); line('внизу ДО',[e for e in E if e['pre']<=.25])
for k in('g1','g2','g3','g4'): X=[e for e in E if e[k]=='A']; print('чувств.',k,len(X),*[(md([e['bg'][q] for e in X if e['bg'][q] is not None])) for q in(30,60)])
r=lambda x,n=2:None if x is None else round(x,n)
print('A:',[(e['s'][:-4],u(e['T'])) for e in E if e['g']=='A'])
for e in E:
    if e['s'][:-4] in('POWER','ENA','FIGHT','SKY','AAVE','MMT','ZEC','STRK'): print(e['s'][:-4],u(e['T']),e['g'],'d%',r(100*e['d'],1),'спот',e['sd'] and r(100*e['sd'],1),'c',r(e['c'],3),'m',r(e['m'],3),'доВниз',r(e['pre']),'OI',r(e['oi'],3),'bid/ask1%',r(e['db'],1),r(e['da'],1),'прод/глуб',r(e['sell']),'ход',r(e['y'][30]),r(e['y'][60]),'-фон',r(e['bg'][30]),r(e['bg'][60]))

import sys,csv,io,zipfile,hashlib,collections,datetime as dt,pathlib,json
from decimal import Decimal as D
sys.path.insert(0,sys.argv[1]+'/code/tools/a1'); import detector as A, oracle
P=['BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','DOGEUSDT','LINKUSDT']; ms=lambda *a:int(dt.datetime(*a,tzinfo=dt.timezone.utc).timestamp()*1000); u=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%d.%m %H:%M')
S0,W0,W1=ms(2025,2,1),ms(2025,3,1),ms(2025,6,1); tot=collections.Counter(); react=[]; opened=[]; out={}
for s in P:
    raw=[]
    for m in range(2,6):
        with zipfile.ZipFile(f'{sys.argv[1]}/zip/{s}-15m-2025-{m:02d}.zip') as z: raw+=[r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r[0].isdigit()]
    t=[int(r[0]) for r in raw]; assert t==list(range(S0,W1,A.M15)),(s,'пропуск/повтор'); assert all(int(r[6])==int(r[0])+A.M15-1 for r in raw)
    f=lambda x:(lambda q:(_ for _ in ()).throw(ValueError(x)) if q!=D(x) else format(q,'f'))(D(x).quantize(D('0.00000001')))
    h=hashlib.sha256(''.join(','.join([r[0]]+[f(x) for x in r[1:5]])+'\n' for r in raw).encode()).hexdigest()
    b=[A.bar(int(r[0]),*r[1:5]) for r in raw]; d=A.Detector(s); ev=[e for m in b for e in d.feed(m)]; end=d.reset(W1,'end')
    # второй расчёт на всём ряде
    flat=sorted([(e['kind'],e['side'],e['T'],e['key'][2],e['key'][3],e.get('reason')) for e in ev],key=repr); same=flat==sorted(oracle.find(b,'long')+oracle.find(b,'short'),key=repr)
    ob=collections.defaultdict(list)
    for e in ev: ob[e['key']].append(e)
    c=collections.Counter()
    for k,v in ob.items():
        e=v[-1]; side=k[1]
        if e['kind'] not in('reject','reaction'): continue
        if not W0<=e['T']<W1: c['вне окна' if e['T']<W0 else 'ровно 01.06']+=1; continue
        c['встречи',side]+=1; c['свипы',side]+=v[0]['kind']=='sweep'; c['choch',side]+=any(x['kind']=='choch' for x in v); c['начало в феврале']+=k[3]+A.H1<W0
        c['причина',e.get('reason') or 'реакция']+=1
        if e['kind']=='reaction': c['реакции',side]+=1; react.append((s,side,e))
    for e in end: opened.append((s,e['side'],e))
    print(s,'свечей',len(b),'sha',h); out[s]=h
    print('  ',{f'{a} {q}':c[a,q] for a in('встречи','свипы','choch','реакции') for q in('long','short')},'| до 01.03:',c['вне окна'],'| ровно 01.06 00:00:',c['ровно 01.06'],'| начались в феврале:',c['начало в феврале'],'| не завершены:',len(end),'| второй расчёт совпал:',same)
    print('  ',{k[1]:n for k,n in c.items() if k[0]=='причина'}); tot.update({k:n for k,n in c.items()})
print('ИТОГО',{str(k):n for k,n in tot.items()})
for s,q,e in sorted(react,key=lambda x:x[2]['T']): print('РЕАКЦИЯ',s,q,u(e['T']),'| зона H4 создана',u(e['zone']['made']),'| свип H1 закр.',u(e['key'][3]+A.H1),'| CHoCH',u(e['choch_T']),'| FVG',e['fvg']['low'],e['fvg']['high'],u(e['fvg']['made']))
for s,q,e in opened: print('НЕ ЗАВЕРШЕНА',s,q,'свип закр.',u(e['key'][3]+A.H1),'CHoCH',e['choch_T'] and u(e['choch_T']))

# второй расчёт: другой код, Decimal, оборот из столбца биржи quote_qty, время строкой UTC; для спота ещё и свечи 1s
import sys,csv,io,zipfile,datetime as dt
from decimal import Decimal as D,getcontext; from collections import defaultdict
getcontext().prec=40; mk=sys.argv[1]; lo,hi=int(sys.argv[2]),int(sys.argv[3]); U=10**6 if mk=='spot' else 10**3
def R(p): z=zipfile.ZipFile(p); return csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]),newline=''))
key=lambda t:dt.datetime.fromtimestamp(t//U,dt.timezone.utc).strftime('%H:%M')
A=defaultdict(D);B=defaultdict(D);N=defaultdict(int);cache={}
for x in R(f'zip/{mk}-trades.zip'):
    if not x[0].isdigit(): continue
    s=int(x[4])//U; k=cache.get(s) or cache.setdefault(s,key(int(x[4])))
    if not lo<=int(k[:2])<hi: continue
    y=D(x[3]); N[k]+=1
    if x[5].lower()=='true': B[k]+=y
    else: A[k]+=y
ok=0;bad=[]
for r in R(f'zip/{mk}-1m.zip'):
    if not r[0].isdigit(): continue
    k=key(int(r[0]))
    if not lo<=int(k[:2])<hi: continue
    d=(A[k]-B[k])-(2*D(r[10])-D(r[7]))
    if d==0 and N[k]==int(r[8]): ok+=1
    else: bad.append((k,str(d),N[k]-int(r[8])))
print('второй расчёт',mk,f'{lo:02d}-{hi:02d} ч','минут',ok+len(bad),'дельта совпала',ok,'| не совпало',bad)
if mk=='spot' and lo==0:
    S=defaultdict(lambda:[D(0),D(0),0]);n=0
    for r in R('zip/spot-1s.zip'):
        if r[0].isdigit(): z=S[key(int(r[0]))]; z[0]+=D(r[7]);z[1]+=D(r[10]);z[2]+=int(r[8]);n+=1
    print('свечи 1s:',n,'| минут совпало с M1 по обороту, покупкам и числу:',sum(S[key(int(r[0]))]==[D(r[7]),D(r[10]),int(r[8])] for r in R('zip/spot-1m.zip') if r[0].isdigit()))

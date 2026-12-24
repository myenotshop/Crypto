import json,urllib.request as u,datetime as dt
from concurrent.futures import ThreadPoolExecutor as T
F='https://fapi.binance.com';P='https://data-api.binance.vision/api/v3/';s='STRKUSDT'
def g(x):
    try:return json.load(u.urlopen(x,timeout=20))
    except Exception as e:return {'err':repr(e)[:80]}
t0=int(dt.datetime(2026,12,23,9,tzinfo=dt.timezone.utc).timestamp()*1000);A=t0+3600000
U=[F+'/fapi/v1/time',f'{F}/fapi/v1/klines?symbol={s}&interval=5m&startTime={t0}&limit=200',f'{F}/fapi/v1/klines?symbol={s}&interval=1m&startTime={A}&limit=500',f'{P}klines?symbol={s}&interval=5m&startTime={t0}&limit=200',f'{F}/futures/data/openInterestHist?symbol={s}&period=5m&startTime={t0}&limit=200',f'{F}/fapi/v1/openInterest?symbol={s}',f'{F}/fapi/v1/depth?symbol={s}&limit=1000',f'{P}depth?symbol={s}&limit=1000']
with T(4) as t: tm,k,m,sp,oh,oi,d,ds=t.map(g,U)
now=tm['serverTime'];h=lambda x:dt.datetime.fromtimestamp(x/1000,dt.timezone.utc).strftime('%H:%M');print('сервер',h(now))
f=lambda K,i:' '.join([h(K[i][0]),*[x.rstrip('0') for x in K[i][1:5]],f"q{float(K[i][7])/1e3:.0f}k d{(2*float(K[i][10])/max(float(K[i][7]),1)-1)*100:+.0f}%"])
k=[x for x in k if x[6]<now];m=[x for x in m if x[6]<now];S_=[x for x in sp if x[6]<now] if isinstance(sp,list) else sp
i0=next(i for i,x in enumerate(k) if x[0]==A-300000);print('USD-M M5:',*[f(k,i) for i in range(max(0,i0-4),min(len(k),i0+14))],sep='\n ')
print('всего M5 после фиксации',len(k)-1-i0,'макс',max([x[2] for x in k[i0+1:]] or [0]),'мин',min([x[3] for x in k[i0+1:]] or [0]),'посл',k[-1][4])
if isinstance(S_,list): j=[i for i,x in enumerate(S_) if A-600000<=x[0]<A+1200000];print('спот:',*[f(S_,i) for i in j],sep='\n ')
else: print('спот',S_)
E=None;st='ждём закрытие >0.05468';lo=False
for x in m:
    q=[float(z) for z in x[1:5]];c5=(x[0]+60000)%300000==0
    if E is None and st[0]=='ж':
        if q[2]<.05419: print('ОТМЕНА до подтверждения',h(x[0]));break
        if c5 and q[3]>.05468: st='р';print('M5 закрылась выше, T=',h(x[0]+60000),x[4])
    elif st=='р' and E is None:
        if q[2]<.05419: print('отмена/провал через зону',h(x[0]));break
        if q[2]<=.05468: E=h(x[0]);print('ретест, минута',E,x[1:5])
        elif q[1]>=.05505: print('цель1 без ретеста',h(x[0]));st='м'
    elif E:
        a,b=q[2]<=.05419,q[1]>=.05505
        if a or b: print('после ретеста:','стоп' if a else '','цель1' if b else '',h(x[0]));break
else: print('статус',st,'вход',E)
if isinstance(oh,list): print('OI',[(h(x['timestamp']),round(float(x['sumOpenInterest'])/1e6,3)) for x in oh if t0+2400000<=x['timestamp']<=A+3600000][:14],'сейчас',oi.get('openInterest'),h(oi['time']))
for n,b in(('USD-M',d),('спот',ds)):
    if 'bids' not in b: print(n,b);continue
    B,Q=[[(float(p),float(v)) for p,v in b[z]] for z in('bids','asks')];c=(B[0][0]+Q[0][0])/2
    print(n,'bid/ask',B[0][0],Q[0][0],'глубина 0.5%% тыс USDT %.0f/%.0f, 1%% %.0f/%.0f'%tuple(sum(p*v for p,v in L if abs(p/c-1)<=w)/1e3 for w in(.005,.01) for L in(B,Q)))
for t in(.05505,.05555): print(t,'R без расходов %.2f, с 0.10%% %.2f'%((t-.05468)/(.05468-.05419),((t-.05468)-.001*.05468)/((.05468-.05419)+.001*.05468)))

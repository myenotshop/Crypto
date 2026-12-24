import json,urllib.request as u,time
from concurrent.futures import ThreadPoolExecutor as T
def g(x):
    try:
        t=time.time();r=u.urlopen(x,timeout=20);return json.load(r),round((time.time()-t)*1000),dict(r.headers)
    except Exception as e:
        b=''
        try:b=e.read()[:160]
        except Exception:pass
        return 'ERR %s %s'%(e,b),0,{}
def book(n,x,f):
    d,ms,h=g(x)
    if isinstance(d,str):return n+' '+d
    b,a=f(d); b=[(float(p[0]),float(p[1])) for p in b];a=[(float(p[0]),float(p[1])) for p in a]
    m=(b[0][0]+a[0][0])/2
    return f"{n}: уровней {len(b)}/{len(a)}, охват -{100*(m-b[-1][0])/m:.3f}% / +{100*(a[-1][0]-m)/m:.3f}%, спред {10000*(a[0][0]-b[0][0])/m:.3f} б.п., сумма {sum(p*q for p,q in b)/1e6:.1f}/{sum(p*q for p,q in a)/1e6:.1f} млн, {ms} мс, вес {h.get('x-mbx-used-weight-1m') or h.get('X-MBX-USED-WEIGHT-1M')} ключи {[k for k in d if k not in('bids','asks')]}"
bn=lambda d:(d['bids'],d['asks']); by=lambda d:(d['result']['b'],d['result']['a']); ok=lambda d:(d['data'][0]['bids'],d['data'][0]['asks'])
J=[]
for s in('BTCUSDT','ETHUSDT','DOGEUSDT'):
    J+=[(f'BinFut {s}',f'https://fapi.binance.com/fapi/v1/depth?symbol={s}&limit=1000',bn),(f'BinSpot {s}',f'https://data-api.binance.vision/api/v3/depth?symbol={s}&limit=5000',bn),(f'BybitLin {s}',f'https://api.bybit.com/v5/market/orderbook?category=linear&symbol={s}&limit=1000',by)]
J+=[('BinFut RPI ETH','https://fapi.binance.com/fapi/v1/rpiDepth?symbol=ETHUSDT&limit=1000',bn),('BybitSpot ETH','https://api.bybit.com/v5/market/orderbook?category=spot&symbol=ETHUSDT&limit=1000',by),('OKX ETH-SWAP full','https://www.okx.com/api/v5/market/books-full?instId=ETH-USDT-SWAP&sz=5000',ok)]
R=[('fut aggTrade','https://fapi.binance.com/fapi/v1/aggTrades?symbol=ETHUSDT&limit=1'),('spot aggTrade','https://data-api.binance.vision/api/v3/aggTrades?symbol=ETHUSDT&limit=1'),('fut trades','https://fapi.binance.com/fapi/v1/trades?symbol=ETHUSDT&limit=1'),('fut historicalTrades','https://fapi.binance.com/fapi/v1/historicalTrades?symbol=ETHUSDT&limit=1'),('bybit OI','https://api.bybit.com/v5/market/open-interest?category=linear&symbol=ETHUSDT&intervalTime=5min&limit=1'),('fut allForceOrders','https://fapi.binance.com/fapi/v1/allForceOrders?symbol=ETHUSDT')]
with T(5) as t:
    print(*t.map(lambda j:book(*j),J),sep='\n'); print(*t.map(lambda r:(r[0],str(g(r[1])[0])[:260]),R),sep='\n')
i,_,_=g('https://fapi.binance.com/fapi/v1/exchangeInfo'); j,_,_=g('https://data-api.binance.vision/api/v3/exchangeInfo?permissions=SPOT')
if isinstance(i,dict) and isinstance(j,dict):
    P=[x for x in i['symbols'] if x['contractType']=='PERPETUAL' and x['status']=='TRADING' and x['quoteAsset']=='USDT']; sp={x['symbol'] for x in j['symbols'] if x['status']=='TRADING'}
    no=[x['symbol'] for x in P if x['symbol'] not in sp]; m=[s for s in no if s.startswith('1') ]
    print('перпы USDT',len(P),'без спота с тем же именем',len(no),'из них с множителем 1000…',len(m),m[:8]); print('типы',{k:sum(x.get('underlyingType')==k for x in P) for k in {x.get('underlyingType') for x in P}})
    print('лимиты фьюч',i['rateLimits'],'спот',j['rateLimits'])

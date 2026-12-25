from depth import *
a=load('replay.json')
t=a['cut']-95*60000
P('prior').mkdir(exist_ok=True)
def get(symbol):
    if stop.is_set(): return
    try:
        z=fetch('klines?'+q.urlencode(dict(symbol=symbol,interval='1m',limit=1440,endTime=t-1)))
        assert len(z)==1440 and z[-1][6]==t-1
        save("prior/"+symbol+".json",z)
    except Exception as x:
        if isinstance(x,e.HTTPError) and x.code in (403,418,429,451):stop.set()
        print(symbol,str(x)[:85],flush=True)
with cf.ThreadPoolExecutor(5) as pool:list(pool.map(get,[x['symbol'] for x in match(a)]))

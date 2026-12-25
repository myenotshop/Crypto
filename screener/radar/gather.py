import urllib.request as u, urllib.parse as q, urllib.error as e, json, time, os, threading, concurrent.futures as cf, pathlib, datetime
P=pathlib.Path
ROOT='https://fapi.binance.com/fapi/v1/'
stop=threading.Event()
def fetch(path):
    with u.urlopen(ROOT+path,timeout=15) as a:
        if int(a.headers.get('x-mbx-used-weight-1m','0'))>1850: stop.set()
        return json.load(a)
def load(f): return json.loads(P(f).read_text())
def save(f,x): P(f).write_text(json.dumps(x,separators=(',',':')))
def coins(info):
    return sorted({x['symbol'] for x in info['symbols'] if x['status']=='TRADING' and x['contractType']=='PERPETUAL' and x['quoteAsset']=='USDT' and x['underlyingType']=='COIN' and x['symbol'].endswith('USDT') and x['symbol'].replace('_','').isalnum()})
if __name__=='__main__':
    if not P('exchangeInfo.json').exists(): save('exchangeInfo.json',fetch('exchangeInfo'))
    tickers=coins(load('exchangeInfo.json'))
    t=load('cut.json') if P('cut.json').exists() else fetch('time')['serverTime']//60000*60000
    save('cut.json',t);P('raw').mkdir(exist_ok=True)
    print(len(tickers),t,datetime.datetime.fromtimestamp(t/1000,datetime.timezone.utc),flush=True)
    def work(sym):
        path='raw/'+sym+'.json'
        if stop.is_set() or P(path).exists():return
        try:
            bars=fetch('klines?'+q.urlencode(dict(symbol=sym,interval='1m',limit=480,endTime=t-1)))
            if len(bars)!=480 or bars[-1][6]!=t-1:raise ValueError('bad window')
            save(path,bars)
        except Exception as err:
            if isinstance(err,e.HTTPError) and err.code in (403,418,429,451):stop.set()
            print(sym,str(err)[:60],flush=True)
        time.sleep(.2)
    with cf.ThreadPoolExecutor(10) as pool:
        for i,_ in enumerate(pool.map(work,tickers)):
            if i%100==99:print(i+1,flush=True)
    print('done',len(list(P('raw').glob('*.json'))))


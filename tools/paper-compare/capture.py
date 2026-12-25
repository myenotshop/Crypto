"""One public-only control sample. Run in a new empty output directory."""
from pathlib import Path as P
import concurrent.futures as cf
import json, time, urllib.request as u,urllib.parse,urllib.error as err,threading
stop=threading.Event()
root='https://fapi.binance.com/fapi/v1/'
def get(path):
    with u.urlopen(root+path,timeout=15) as response:
        if int(response.headers.get('x-mbx-used-weight-1m',0))>=1400:
            stop.set()
        return json.load(response)
def save(path,obj):
    with P(path).open('x') as f: json.dump(obj,f,separators=(',',':'))
def main():
    P('raw').mkdir()
    info=get('exchangeInfo')
    save('exchangeInfo.json',info)
    names=sorted({x['symbol'] for x in info['symbols'] if x['status']=='TRADING' and x['contractType']=='PERPETUAL' and
        x['quoteAsset']=='USDT' and x.get('underlyingType')=='COIN' and x['symbol'].endswith('USDT') and x['symbol']!='BTCUSDT'
        and x['symbol'].replace('_','').isalnum()})
    t=get('time')['serverTime']//60000*60000
    tick=get('ticker/24hr')
    save('ticker.json',tick)
    save('cut.json',t)
    print('universe',len(names),'T',t,'tick_received',int(time.time()*1000),flush=True)
    def work(symbol):
        if stop.is_set():return
        try:
            rows=get('klines?'+urllib.parse.urlencode(dict(symbol=symbol,limit=95,interval='1m',endTime=t-1)))
            if len(rows)!=95 or rows[-1][6]!=t-1: raise ValueError('window')
            save('raw/'+symbol+'.json',rows)
        except Exception as e:
            if isinstance(e,err.HTTPError) and e.code in (403,418,429,451):stop.set()
            print(symbol,type(e).__name__,flush=True)
        time.sleep(.12)
    with cf.ThreadPoolExecutor(9) as pool:
        for j,_ in enumerate(pool.map(work,names)):
            if j%100==99:print(j+1,flush=True)
    print('finished',int(time.time()*1000),'available',len(list(P('raw').glob('*.json'))))
if __name__=='__main__':main()

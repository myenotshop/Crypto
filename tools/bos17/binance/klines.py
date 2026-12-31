"""Read only Binance USD-M perpetual contract klines. No credentials, no orders."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = 'https://fapi.binance.com/fapi/v1/'
TFS = {'15m': 900, '1m': 60, '1h': 3600}
END = int(datetime(2026, 12, 31, tzinfo=timezone.utc).timestamp())
BLOCK = 8000
PAGE = 1000
LOCK = threading.Lock()
RESUME = 0
HALT = threading.Event()

def sha(b):
    return hashlib.sha256(b).hexdigest()

def write(path, b):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_bytes(b)
    tmp.replace(path)

def iso(t):
    return datetime.fromtimestamp(t,timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')

def read_url(url):
    global RESUME
    for attempt in range(5):
        with LOCK:
            time.sleep(max(0, RESUME-time.monotonic()))
            if HALT.is_set():
                raise RuntimeError('service rejected batch')
            RESUME=time.monotonic()+0.30
        try:
            with urlopen(url, timeout=22) as r:
                used = int(r.headers.get('x-mbx-used-weight-1m', '0'))
                if used >= 1600:
                    with LOCK:
                        RESUME=max(RESUME,time.monotonic()+62)
                return r.read()
        except HTTPError as ex:
            if ex.code in {418,403,451}:
                HALT.set()
                raise
            if ex.code==429:
                with LOCK:
                    RESUME=max(RESUME,time.monotonic()+max(62,int(ex.headers.get('Retry-After','62'))))
            elif ex.code<500:
                raise
        except (TimeoutError, URLError, ConnectionError):
            pass
        time.sleep(2**attempt)
    raise RuntimeError('retries exhausted: '+url)

def validate(raw,t0,step):
    rows=json.loads(raw)
    if not isinstance(rows,list) or len(rows)!=PAGE:
        raise ValueError(('wrong page',t0,len(rows)))
    bars=[]
    for i,row in enumerate(rows):
        t=t0+i*step
        if len(row)!=12 or row[0]!=t*1000 or row[6]!=(t+step)*1000-1 or t+step>END:
            raise ValueError(('gap, order, or unclosed bar',t))
        o,h,l,c,v=map(float,row[1:6])
        if not all(map(math.isfinite,(o,h,l,c,v))) or not 0<l<=min(o,c)<=max(o,c)<=h or v<0:
            raise ValueError(('OHLCV',t))
        bars.append((t,o,h,l,c,v))
    return bars

def fetch(root,asset,tf,t0):
    step=TFS[tf]
    q=urlencode(dict(symbol=asset+'USDT',interval=tf,startTime=t0*1000,
                     endTime=(t0+step*PAGE)*1000-1,limit=PAGE))
    url=BASE+'klines?'+q
    file=root/'cache'/(asset+'USDT_'+tf+'_'+str(t0)+'.json')
    receipt=file.with_suffix('.sha256')
    if file.exists() and receipt.exists() and sha(file.read_bytes())==receipt.read_text().strip():
        raw=file.read_bytes()
        bars=validate(raw,t0,step)
    else:
        raw=read_url(url)
        bars=validate(raw,t0,step)
        write(file,raw)
        write(receipt,sha(raw).encode())
    return bars,(file.name,sha(raw),url)

def pack(bars):
    # Standard compact JSON, timestamp seconds. Convert integral floats like JSON.stringify.
    return json.dumps({k:[int(v) if int(v)==v else v for v in values]
                       for k,values in zip('tohlcv',zip(*bars))},
                      allow_nan=False,separators=(',',':')).encode()

def collect(root,old,assets,blocks):
    (root/'cache').mkdir(parents=True,exist_ok=True)
    now=json.loads(read_url(BASE+'time'))['serverTime']
    if now<END*1000:
        raise ValueError('requested history includes bars not yet closed')
    manifest=[]
    receipts=[]
    pending={}
    tasks={}
    failed=[]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for tf,step in TFS.items():
            for i in range(blocks):
                for asset in assets:
                    name=('older' if i else '')+asset+tf+'.json'
                    t0=END-(i+1)*BLOCK*step
                    pending[name]={}
                    for s in range(0,BLOCK,PAGE):
                        tasks[pool.submit(fetch,root,asset,tf,t0+step*s)]=(name,t0,step,s)
        for f in as_completed(tasks):
            name,t0,step,s=tasks[f]
            try:
                bars,receipt=f.result()
            except Exception as ex:
                print('FAILED',name,s,repr(ex),flush=True)
                failed.append((name,s))
                continue
            receipts.append(receipt)
            pending[name][s]=bars
            if len(pending[name])*PAGE!=BLOCK:
                continue
            series=[b for s in sorted(pending[name]) for b in pending[name][s]]
            if [b[0] for b in series]!=list(range(t0,t0+BLOCK*step,step)):
                raise ValueError('block gap '+name)
            raw=pack(series)
            dest=root/name
            if dest.exists() and dest.read_bytes()!=raw:
                raise FileExistsError('existing different data, choose clean directory: '+str(dest))
            write(dest,raw)
            key=[name,str(BLOCK),iso(t0),iso(series[-1][0]),sha(raw)]
            before=old.get(name)
            if before and key[:4]!=before[:4]:
                raise ValueError('old interval mismatch '+name)
            status='new' if not before else 'equal_bytes' if before==key else 'same_bounds_other_bytes'
            manifest.append(key+[status])
            print(len(manifest),name,status,flush=True)
    for name,header,rows in [
            ('manifest.csv',['source','n','startUTC','endUTC','sha256_raw_json','vs_old'],manifest),
            ('requests.csv',['cache','sha256','url'],receipts)]:
        with (root/name).open('w',encoding='utf8',newline='') as out:
            w=csv.writer(out)
            w.writerow(header)
            w.writerows(sorted(rows))
    if failed or len(manifest)!=len(assets)*blocks*len(TFS):
        raise RuntimeError(f'incomplete source set: {failed}')

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('out',type=Path)
    ap.add_argument('--old',type=Path,help='round2/out18/sources.csv')
    args=ap.parse_args()
    old={}
    if args.old:
        with args.old.open(encoding='utf8') as inp:
            old={r[0]:r for r in list(csv.reader(inp))[1:]}
    collect(args.out,old,['BTC','ETH','SOL','XRP','LINK'],2)

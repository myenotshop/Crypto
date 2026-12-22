"""Continuous Feb–May 2025. Cross-check M1 vs M5 before forming any M15."""
import csv, hashlib, io, json, sys, zipfile
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal as D

COINS = 'BTC ETH SOL XRP DOGE LINK'.split()
def month_start(month):
    return int(datetime(2025,month,1,tzinfo=timezone.utc).timestamp()*1000)

def read(base,coin,month,minutes,manifest):
    path=base/f'{coin}USDT-{minutes}m-2025-{month:02d}.zip'
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:
        raise ValueError(f'{path.name}: SHA256')
    step=minutes*60000
    start=month_start(month)
    with zipfile.ZipFile(path) as z, z.open(path.stem+'.csv') as raw:
        reader=csv.DictReader(io.TextIOWrapper(raw))
        rows=[]
        for i,row in enumerate(reader):
            t=start+i*step
            if int(row['open_time'])!=t or int(row['close_time'])!=t+step-1:
                raise ValueError(f'{path.name}: time at {t}')
            o,h,l,c,v=[D(row[k]) for k in ('open','high','low','close','quote_volume')]
            if not all(x.is_finite() for x in (o,h,l,c,v)) or not (0<l<=min(o,c)<=max(o,c)<=h and v>=0):
                raise ValueError(f'{path.name}: invalid OHLCV at {t}')
            qty,buy=D(row['volume']),D(row['taker_buy_quote_volume'])
            if not(0<=buy<=v and qty.is_finite() and qty>=0 and (qty==0)==(v==0)):
                raise ValueError(f'{path.name}: bad flow at {t}')
            rows.append((t,o,h,l,c,v,qty,buy))
    if len(rows)*step!=month_start(month+1)-start:
        raise ValueError(f'{path.name}: incomplete month')
    manifest.append([path.name,digest,len(rows)])
    return rows

def pack(g):
    return (g[0][0],g[0][1],max(r[2] for r in g),min(r[3] for r in g),g[-1][4],*(sum(r[j] for r in g) for j in (5,6,7)))

def data(folder,report=None):
    out={}; manifest=[]
    for coin in COINS:
        series=out[coin]=[]
        for month in range(2,6):
            rows=read(folder,coin,month,1,manifest)
            for i,r in enumerate(read(folder,coin,month,5,manifest)):
                m=pack(rows[i*5:i*5+5])
                if m[:5]!=r[:5] or m[5:]!=r[5:]:
                    raise ValueError(f'{coin}: M1 vs M5 at {r[0]}')
            for i in range(0,len(rows),15):
                t,*values=pack(rows[i:i+15])
                series.append([t,*map(float,values)])
    if report:
        Path(report).write_text(json.dumps(manifest,indent=1)+'\n',encoding='utf8')
    return json.dumps(out,separators=(',',':'),allow_nan=False)
if __name__=='__main__':
    print(data(Path(sys.argv[1]),sys.argv[2]))

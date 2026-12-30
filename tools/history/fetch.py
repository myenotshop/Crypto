"""Public Binance M1, fixed whitelist. No keys, no trading API."""
import calendar,concurrent.futures as cf,hashlib,io,json,os,re,sys,time,urllib.request,zipfile
from pathlib import Path
SYMBOLS='BTCUSDT ETHUSDT SOLUSDT XRPUSDT DOGEUSDT BNBUSDT ADAUSDT LINKUSDT ZECUSDT STRKUSDT'.split()
MONTHS=['2025-11','2025-12']+[f'2026-{m:02d}' for m in range(1,7)]
BASE='https://data.binance.vision/data/futures/um/monthly/klines'
def get(url,maximum):
    with urllib.request.urlopen(url,timeout=32) as r:
        if r.status!=200:raise ValueError(r.status)
        b=r.read(maximum+1)
        if len(b)>maximum:raise ValueError('size')
        return b
def verify(data,name,pin):
    if hashlib.sha256(data).hexdigest()!=pin:raise ValueError('checksum')
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        filename=name[:-4]+'.csv'
        if z.namelist()!=[filename] or z.getinfo(filename).file_size>24000000:raise ValueError('member')
        if z.testzip():raise ValueError('crc')
def archive(root,pair):
    sym,month=pair
    name=f'{sym}-1m-{month}.zip'
    url=f'{BASE}/{sym}/1m/{name}'
    dest=root/name
    for retry in range(3):
        try:
            fields=get(url+'.CHECKSUM',4096).decode().strip().split()
            if len(fields)!=2 or not re.fullmatch('[a-fA-F0-9]{64}',fields[0]) or fields[1].lstrip('*')!=name:
                raise ValueError('checksum record')
            pin=fields[0].lower()
            data=dest.read_bytes() if dest.exists() else get(url,16_000_000)
            verify(data,name,pin)
            if not dest.exists():
                tmp=dest.with_suffix('.part')
                tmp.write_bytes(data)
                os.replace(tmp,dest)
            print(name,pin[:10],flush=True)
            return dict(name=name,sha256=pin,bytes=len(data),url=url)
        except Exception as exc:
            reason=str(exc)[:120]
            if retry<2:time.sleep(2**retry)
    print(name,reason,flush=True)
    return dict(name=name,url=url,error=reason)
if __name__=='__main__':
    root=Path(sys.argv[1])
    root.mkdir(exist_ok=True,parents=True)
    with cf.ThreadPoolExecutor(max_workers=5) as pool:
        records=list(pool.map(lambda x:archive(root,x),[(s,m) for s in SYMBOLS for m in MONTHS]))
    (root/'manifest.json').write_text(json.dumps(records,sort_keys=True,indent=1)+'\n')
    print('ok',sum('sha256' in row for row in records))

"""Read only requested OHLC rows. Scale and hashes must match prices.py exactly."""
from pathlib import Path
from functools import lru_cache
import zipfile, prices, time, statistics, sys

@lru_cache(None)
def index(path):
    with zipfile.ZipFile(path) as z:
        lines=z.read(z.namelist()[0]).splitlines()[1:]
    rows=[row.split(b',',5)[:5] for row in lines if row]
    scale=max(len(v.partition(b'.')[2]) for r in rows for v in r[1:])
    return rows, {int(r[0])//1000:i for i,r in enumerate(rows)}, scale

def read(folder,t):
    rows,by_time,k=index(Path(folder)/t['файл'])
    start=by_time[t['с']]
    def dec(x):
        w,_,f=x.partition(b'.')
        if not w.isdigit() or (f and not f.isdigit()): raise ValueError(x)
        return int(w+f.ljust(k,b'0'))
    out=[[int(r[0])//1000,*map(dec,r[1:])] for r in rows[start:start+t['свечей']]]
    if len(out)!=t['свечей'] or prices.mark(out)!=t['отпечаток свечей']:
        raise ValueError(t['id'])
    return out

def baseline(folder,t):
    data=prices.candles(folder,t)
    if prices.mark(data)!=t['отпечаток свечей']: raise ValueError(t['id'])
    return data

def benchmark(folder):
    sample=[x for x in prices.tasks() if (folder/x['файл']).is_file()][:48]
    if len(sample)!=48: raise ValueError('need 48')
    print('sample', [x['id'] for x in sample])
    print('files',len({x['файл'] for x in sample}),'candles',sum(x['свечей'] for x in sample))
    times={baseline:[],read:[]}
    for i in range(6):
        outputs=[]
        for fn in ([baseline,read] if i%2==0 else [read,baseline]):
            prices.load.cache_clear()
            index.cache_clear()
            start=time.perf_counter()
            outputs.append([fn(folder,x) for x in sample])
            times[fn].append(time.perf_counter()-start)
        if outputs[0]!=outputs[1]:raise ValueError('mismatch')
    for fn,v in times.items():print(fn.__name__,v,'median',statistics.median(v))
    print('ratio',statistics.median(times[baseline])/statistics.median(times[read]))
if __name__=='__main__': benchmark(Path(sys.argv[1]))

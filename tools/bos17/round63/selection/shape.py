"""Anonymous coordinates, not exchange prices. Scale independently per chart."""
import csv,json,sys,hashlib,datetime
from pathlib import Path
root=Path(__file__).parent
series={}
for s in csv.DictReader((root/'../../windows2/counts.csv').open()):
    if s['tf'] not in ['1h','15m']:continue
    name=('older' if s['block']=='older' else '')+s['coin']+s['tf']+'.json'
    blob=(Path(sys.argv[1])/name).read_bytes()
    if hashlib.sha256(blob).hexdigest()!=s['sha256_source']:raise ValueError(name)
    b=json.loads(blob)
    series.setdefault((s['coin']+'USDT',s['tf']),[]).append(b)
def utc(s):return int(datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())
with Path(sys.argv[2]).open('x',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['alias','bar','o','h','l','c'])
    for row in csv.DictReader((root/'blind.csv').open()):
        start=utc(row['start_utc'])
        b,=[b for b in series[row['instrument'],row['tf']] if start in b['t']]
        i=b['t'].index(start)
        end=utc(row['end_exclusive_utc'])
        step=(end-start)//96
        assert b['t'][i:i+96]==list(range(start,end,step)) and b['t'][i+72]==utc(row['last24_start_utc'])
        bars=list(zip(*(b[x][i:i+96] for x in 'ohlc')))
        lo=min(q[2] for q in bars)
        hi=max(q[1] for q in bars)
        for n,bar in enumerate(bars,1):
            w.writerow([row['alias'],n,*[round((p-lo)/(hi-lo)*10000) for p in bar]])

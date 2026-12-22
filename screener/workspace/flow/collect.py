"""Reproduce the one-day archive from checksummed public futures data and local M1."""
from collections import deque
import csv,hashlib,io,json,sys,zipfile
from datetime import datetime,timezone
from pathlib import Path
from decimal import Decimal as D
DAY='2025-05-18'
BEGIN=1747526400000
END=BEGIN+86400000

def checked(path,manifest):
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    if sha!=Path(str(path)+'.CHECKSUM').read_text().split()[0]:raise ValueError(path)
    manifest[path.name]=sha
    with zipfile.ZipFile(path) as z,z.open(path.stem+'.csv') as f:
        yield from csv.reader(io.TextIOWrapper(f,encoding='utf-8'))

def extract(src,klines,pair,manifest):
    def read(kind):
        return checked(src/f'{pair}-{kind}-{DAY}.zip',manifest)
    oi={}
    reader=read('metrics')
    assert next(reader)[:3]==['create_time','symbol','sum_open_interest']
    for stamp,sym,v,*_ in reader:
        t=int(datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc).timestamp()*1000)
        if sym!=pair or not (BEGIN<=t<END and t%300000==0 and t not in oi and D(v)>0):raise ValueError(stamp)
        oi[t]=D(v)
    if len(oi)!=288:raise ValueError('metrics gap')
    minutes=[[D(0),D(0),D(0),0,None,None,deque(maxlen=24)] for _ in range(1440)]
    reader=read('aggTrades')
    expected='agg_trade_id price quantity first_trade_id last_trade_id transact_time is_buyer_maker'.split()
    if next(reader)!=expected:raise ValueError('trades schema')
    last=None
    jumps=0
    for id_,price,qty,first,end,time,maker in reader:
        i,t,p,q=int(id_),int(time),D(price),D(qty)
        if not (p>0 and q>0 and BEGIN<=t<END and maker in ('true','false')):raise ValueError(id_)
        if last is not None and i<=last:raise ValueError('non-increasing aggregate ID')
        if last is not None and i!=last+1:jumps+=1
        last=i
        j=4 if maker=='false' else 5
        v=p*q
        r=minutes[(t-BEGIN)//60000]
        r[0]+=q;r[1]+=v;r[3]+=1
        if p*100!=int(p*100) or q*1000!=int(q*1000):raise ValueError('precision')
        r[6].append([t%60000,int(p*100),int(q*1000)*(1 if j==4 else -1)])
        if j==4:r[2]+=v
        if r[j] is None or v>r[j][3]:r[j]=[t,p,q,v]
    candles=checked(klines/f'{pair}-1m-2025-05.zip',manifest)
    fields=next(candles)
    candles=[dict(zip(fields,a)) for a in candles if BEGIN<=int(a[0])<END]
    if len(candles)!=1440:raise ValueError('candles')
    rows=[]
    for i,(c,r) in enumerate(zip(candles,minutes)):
        t=BEGIN+60000*i
        if int(c['open_time'])!=t or int(c['close_time'])!=t+59999 or r[3]==0:raise ValueError(t)
        op,h,l,cl,qty,vol,buy=(D(c[k]) for k in ['open','high','low','close','volume','quote_volume','taker_buy_quote_volume'])
        if not (0<l<=min(op,cl)<=max(op,cl)<=h and 0<=buy<=vol):raise ValueError(t)
        rows.append([t,op,h,l,cl,*r[:4],vol,buy,qty,r[4],r[5],list(r[6])])
    deviations=[sum(x[a]-x[b] for x in rows) for a,b in [(5,11),(6,9),(7,10)]]
    expected=[D(0)]*3 if pair=='ETHUSDT' else list(map(D,['-0.582','-60388.68550','-60388.68550']))
    if deviations!=expected:raise ValueError((pair,'unexpected daily differences',deviations))
    for a,b in [(5,11),(6,9),(7,10)]:
        print(pair,'residual',a,sum(x[a]-x[b] for x in rows),'total',sum(x[a] for x in rows))
    for n in (1,5,15):
        gaps=sum(any(sum(x[a]-x[b] for x in rows[i:i+n]) for a,b in [(5,11),(6,9),(7,10)]) for i in range(0,1440,n))
        boundaries=sum(any(sum(x[a]-x[b] for x in rows[:i]) for a,b in [(5,11),(6,9),(7,10)]) for i in range(n,1440,n))
        print(pair,n,'different intervals',gaps,'nonzero cumulative differences at boundaries',boundaries)
    print(pair,'aggregates',sum(x[8] for x in rows),'ID jumps',jumps,'OI',len(oi))
    for k in [60,15,5]:
        win=rows[1050-k:1050]
        print(k,'tape',sum(2*x[7]-x[6] for x in win),'candles',sum(2*x[10]-x[9] for x in win))
    if jumps:raise ValueError('aggregate ID gaps')
    return dict(rows=rows,oi=sorted(oi.items()))

def extract_all(src,klines):
    hashes={}
    obj={pair:extract(src,klines,pair,hashes) for pair in ['ETHUSDT','BTCUSDT']}
    return dict(start=BEGIN,markets=obj,sha256=hashes)

if __name__=='__main__':
    result=extract_all(Path(sys.argv[1]),Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(result,default=lambda v:format(v,'f'),separators=(',',':')))

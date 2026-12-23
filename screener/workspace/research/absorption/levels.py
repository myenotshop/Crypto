"""Independent Bybit linear book readout. No inference about execution or order ownership."""
import json,zipfile,datetime as dt
from decimal import Decimal
from pathlib import Path
from collections import Counter
def analyze(s,times):
    ends=[int(dt.datetime.fromisoformat('2026-12-21T'+x+':00+00:00').timestamp()*1000) for x in times]
    rows=[Counter() for _ in ends]
    bids,asks={},{}
    last=None
    good=False
    pending=None
    f=Path('raw')/f'2026-12-21_{s}USDT_ob200.data.zip'
    prior=0
    with zipfile.ZipFile(f) as z,z.open(z.namelist()[0]) as stream:
        for line in stream:
            r=json.loads(line)
            ts=r['ts']
            if ts>=max(ends):break
            a=r['data']
            assert a['s']==s+'USDT'
            snap=r['type']=='snapshot'
            g=next((j for j,e in enumerate(ends) if 0<e-ts<=300000),None)
            if snap:
                good=True
                bids.clear()
                asks.clear()
                pending=None
            elif last is None or a['u']!=last+1 or ts<prior:
                good=False
                pending=None
                if g is not None:rows[g]['gap']+=1
            last=a['u']
            prior=ts
            active=g is not None and good and not snap and bids
            if active:
                level=max(bids)
                qty=bids[level]
            for side,key in ((bids,'b'),(asks,'a')):
                for px,size in a[key]:
                    price=Decimal(px)
                    value=Decimal(size)
                    if value:side[price]=value
                    else:side.pop(price,None)
            if g is None:
                pending=None
                continue
            c=rows[g]
            c['updates']+=1
            if snap:c['reset']+=1
            if not good or not bids or not asks or max(bids)>=min(asks):
                c['invalid']+=1
                pending=None
                continue
            if not active:continue
            if pending is None and 2*bids.get(level,0)<=qty:
                c['half']+=1
                pending=(ts,level,qty)
            if pending is not None:
                start,p,q=pending
                if max(bids)<p:
                    c['lost']+=1
                    pending=None
                elif ts-start>2000:
                    c['slow']+=1
                    pending=None
                elif bids.get(p,0)>=q:
                    c['refill']+=1
                    pending=None
    assert prior>=max(ends)-10000
    with zipfile.ZipFile(f) as archive:assert archive.testzip() is None
    for t,c in zip(times,rows):print(s,t,dict(c),flush=True)
if __name__=='__main__':
    for s in ['SKY','ENA','POWER','STRK']:
        analyze(s,[l.split()[1] for l in open('dates.txt') if l.split()[0]==s])

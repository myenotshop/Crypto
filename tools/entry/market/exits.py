"""Secondary HQ-IMPACT experiment. Use PYTHONPATH with the pinned impact.py and window.py."""
import gzip, json,sys,hashlib
from pathlib import Path
from statistics import fmean
import impact,window


def run(data):
    for module,sha in [(impact,'37b17bb96a090cb65a5abb6e28c4a3ef162fe330b2ae6037b68634529087d6d7'),
                       (window,'20f905358ceac80a943d56f82286cf32f522eb4f1f5cdfef6ca4b0b7b9482590')]:
        if hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()!=sha:
            raise ValueError('model version')
    seg=data['info']['segment']
    events=data['events']
    frames={x[2]:x for x in events if x[0]=='book'}
    prints=[x for x in events if x[0]=='trade']
    records=[]
    for t0 in range((seg['start']//30000+1)*30000,seg['end']-2500+1,30000):
        recent=[t for t in frames if t<=t0 and t>=seg['start']]
        if not recent:
            records.append(dict(t=t0,skipped='no frame'))
            continue
        a=max(recent)
        end=t0+2500
        wrows=[f for t,f in frames.items() if a<=t<=end]
        tape=[x[2:] for x in prints if t0<=x[2]<=end]
        w=dict(symbol=data['symbol'],price_scale=100000,quantity_scale=10,
               segment=seg,t0=t0,deadline=end,frames=[f[2:5] for f in wrows],
               bid_edge=[f[5] for f in wrows],ask_edge=[f[6] for f in wrows],
               trades=tape,qty_source=['nq']*len(tape))
        try:
            window.check(w,500)
        except window.Rejected as e:
            records.append(dict(t=t0,skipped=str(e)))
            continue
        bid=wrows[0][3][0][0]
        for size,qty in [('50000_STRK',500000),('50000_USDT',50000000000//bid)]:
            for refill in ('none','observed','full'):
                plans={}
                for name in ('whole','burst','twap'):
                    # No second attempt for whole or burst. TWAP parts at +100,...,+2100.
                    sub=dict(w,deadline=end if name=='twap' else t0+100)
                    r=window.simulate(sub,'sell',qty,name,latency=100,max_age=500,refill=refill,
                                      pause=500,parts=5,taker_pct='0.04',maker_pct='0.04')
                    plans[name]=dict(open=r['open'],cost=None if r['open'] else float(r['total']/1000000))
                if plans['whole']!=plans['burst']:
                    raise ValueError('same-time split violates volume conservation')
                one,many=plans['whole']['cost'],plans['twap']['cost']
                diff=None if None in (one,many) else round(one-many,10)
                records.append(dict(t=t0,size=size,qty_units=qty,bid=bid,refill=refill,plans=plans,saving=diff))
    summary=[]
    for size in ('50000_STRK','50000_USDT'):
        for refill in ('none','observed','full'):
            rows=[r for r in records if r.get('refill')==refill and r['size']==size]
            v=[r['saving'] for r in rows if r['saving'] is not None]
            summary.append(dict(size=size,refill=refill,n=len(rows),known=len(v),
                                better=sum(x>0 for x in v),worse=sum(x<0 for x in v),
                                mean=round(fmean(v),6) if v else None,best=max(v,default=None),worst=min(v,default=None)))
    return dict(source=seg['id'],summary=summary,records=records)


if __name__=='__main__':
    result=run(json.loads(gzip.open(sys.argv[1]).read()))
    Path(sys.argv[2]).write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(result['summary'])

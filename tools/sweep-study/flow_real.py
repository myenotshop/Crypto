"""Open sample. Run fetch_open.py first. No private data or orders."""
from pathlib import Path
from collections import Counter
import json
import numpy as np
import pandas as pd
from fetch_open import COINS, MONTHS, verified, link
from flow import Minute,measure,MINUTE as M
START=pd.Timestamp('2025-06-01',tz='UTC').value//10**6
END=pd.Timestamp('2025-12-01',tz='UTC').value//10**6

def read(symbol):
    def join(kind):
        return pd.concat([pd.read_csv(verified(link(symbol,kind,m))) for m in MONTHS],ignore_index=True)
    data=join('1m')
    assert np.array_equal(data.open_time,np.arange(START,END,M))
    assert np.all(data.close_time==data.open_time+M-1)
    assert np.isfinite(data[['open','high','low','close','quote_volume','taker_buy_quote_volume']]).all().all()
    assert ((data.low>0)&(data.low<=data.open)&(data.low<=data.close)&(data.high>=data.open)&(data.high>=data.close)&
            (data.taker_buy_quote_volume>=0)&(data.quote_volume>=data.taker_buy_quote_volume)).all()
    rates=join('fundingRate')
    assert rates.calc_time.is_monotonic_increasing and not rates.calc_time.duplicated().any()
    assert np.isfinite(rates.last_funding_rate).all()
    assert (rates.funding_interval_hours==8).all() and np.array_equal(rates.calc_time//M,np.arange(START,END,480*M)//M)
    return data, rates.calc_time.to_numpy(),rates.last_funding_rate.to_numpy()

def candidates(d):
    # before event i: level window [i-1440,i-60), quiet period [i-60,i)
    up=d.high.shift(61).rolling(1380).max()
    dn=d.low.shift(61).rolling(1380).min()
    high=((d.high>up)&(d.high.shift().rolling(60).max()<=up)).to_numpy()
    low=((d.low<dn)&(d.low.shift().rolling(60).min()>=dn)).to_numpy()
    return high,low

def evaluate(d,i,sign,span,ft,fr,delay):
    """sign +1 for an upper sweep. All returns in bp of entry notional."""
    j=i+5+delay
    t0=int(d.open_time.iat[j])
    entry=float(d.open.iat[j])
    high=d.high.to_numpy()[j:j+360]
    low=d.low.to_numpy()[j:j+360]
    assert len(high)==360 and entry>span
    up=high>=entry+span
    down=low<=entry-span
    touch=np.flatnonzero(up|down)
    k=int(touch[0]) if len(touch) else 359
    op=float(d.open.iat[j+k])
    lab='neither' if not len(touch) else ('both' if up[k] and down[k] else (
        'follow' if bool(up[k])==(sign==1) else 'fade'))
    tend=t0+M*k
    a,b=np.searchsorted(ft,[t0,tend+M])
    t,r=ft[a:b],fr[a:b]
    uncertain=(t==t0)|((t>=tend)&(lab!='neither'))
    result=dict(outcome=lab,exit=tend,entry=entry)
    for name,direction in [('follow',sign),('fade',-sign)]:
        if lab=='neither':move=direction*(float(d.close.iat[j+k])-entry)
        elif lab==name:move=span
        else:move=min(-span,direction*(op-entry))
        funding=-direction*r
        cost=np.where(uncertain,np.minimum(funding,0),funding).sum()
        result[name]=(move/entry+cost)*10000
        result[name+'_fund']=cost*10000
    return result

def events(s):
    d,ft,fr=read(s)
    high,low=candidates(d)
    last={1:-9999,-1:-9999}
    counts=Counter(minutes=len(d),funding=len(ft))
    rows=[]
    for i in np.flatnonzero(high|low):
        i=int(i)
        counts['raw']+=1
        if i+365>=len(d):counts['end']+=1;continue
        if high[i] and low[i]:last[1]=last[-1]=i;counts['both']+=1;continue
        sign=1 if high[i] else -1
        if i-last[sign]<720:counts['cooldown']+=1;continue
        last[sign]=i
        stamp=int(d.open_time.iat[i])
        history={int(t):Minute(int(t),int(t)+M,o,h,l,c,q,v-q) for t,o,h,l,c,v,q in
             d.iloc[i-1440:i+5][['open_time','open','high','low','close','quote_volume','taker_buy_quote_volume']].itertuples(index=False,name=None)}
        rec=measure(history,stamp,stamp+5*M)
        assert rec['side']==sign
        dt=pd.to_datetime(stamp,unit='ms',utc=True)
        row=dict(symbol=s,stamp=stamp,date=str(dt.date()),hour=dt.hour,side=sign,vol=rec['span']/rec['level'],
                 depth=rec['depth'],close=rec['close'],returned=int(rec['returned']),z=rec['z'],
                 refusal=rec['refusal'] or 'eligible')
        counts[row['refusal']]+=1
        for key,letter in zip(['first','mid','last'],'amb'):
            block=rec[key]
            for n,x in block.items():row[letter+n]=x
            row[letter+'v']=block['q']+block['c']
        row['price']=row['ad']-row['bd']
        row['total']=row['ad']/row['av']-row['bd']/row['bv'] if min(row['av'],row['bv'])>0 else None
        for delay in (0,1):
            for key,value in evaluate(d,i,sign,rec['span'],ft,fr,delay).items():
                row[key+str(delay)]=value
        rows.append(row)
    return rows,dict(counts)
if __name__=='__main__':
    import sys
    for s in sys.argv[1:] or COINS:
        rows,c=events(s)
        Path(s+'-events.json').write_text(json.dumps(dict(counts=c,events=rows),allow_nan=False))
        print(s,c,flush=True)

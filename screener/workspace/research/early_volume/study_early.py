"""HQ-EARLY. Only fixed development dates. Times in UTC."""
from collections import defaultdict
import numpy as np
import pandas as pd
from fetch import path, verify, MONTHS, ALTS
from pathlib import Path

K = 100_000_000


def bars(market,s,m):
    p=path(market,s,m)
    verify(p)
    spot=market=='spot'
    r=pd.read_csv(p,header=None,skiprows=int(not spot),usecols=[0,1,2,3,4,6,7,10],
                  dtype={i:str for i in [1,2,3,4,7,10]})
    mult=1000 if spot else 1
    step=5 if spot else 1
    start=pd.Timestamp(m+'-01',tz='UTC')
    t=start.value//1_000_000
    n=start.days_in_month*1440//step
    assert len(r)==n and (r[0]==(t+np.arange(n)*step*60000)*mult).all(),p
    assert (r[6]-r[0]==step*60000*mult-1).all()
    def exact(i):
        # round-trip check: all eight fractional digits stored without truncation
        def scale(x):
            whole,_,frac=x.partition('.')
            if len(frac)>8 or not whole.isdecimal(): raise ValueError(x)
            return int(whole+frac.ljust(8,'0'))
        return np.fromiter(map(scale,r[i]),dtype='int64',count=n)
    df=pd.DataFrame({k:exact(i) for k,i in zip('ohlcqb',[1,2,3,4,7,10])},
                    index=pd.date_range(start,periods=n,freq=f'{step}min'))
    assert (df.l>0).all() and (df.h>=np.maximum(df.o,df.c)).all()
    assert (df.l<=np.minimum(df.o,df.c)).all()
    assert ((df.b>=0)&(df.b<=df.q)).all()
    if spot:
        df.index+=pd.Timedelta(minutes=5)
        return df
    return df


def blocks(x):
    return x.resample('5min',label='right',closed='left').agg(
        dict(o='first',h='max',l='min',c='last',q='sum',b='sum'))


def med2(q):
    return np.sort(np.lib.stride_tricks.sliding_window_view(q.to_numpy(),12),axis=1)[:,5:7].sum(axis=1)


def features(x,btc,spot):
    y=blocks(x)
    assert y.index.equals(btc.index) and (spot is None or y.index.equals(spot.index))
    baseline=np.r_[np.zeros(12,dtype='int64'),med2(y.q)[:-1]]
    # rolling daily sum with arbitrary precision to avoid int64 overflow
    sums=np.cumsum(y.q.to_numpy().astype(object))
    liquid=np.r_[np.zeros(287,bool),(sums[287:]-np.r_[0,sums[:-288]])>=10_000_000*K].astype(bool)
    num=y.c-y.l.rolling(12).min()
    den=y.h.rolling(12).max()-y.l.rolling(12).min()
    f=pd.DataFrame(index=y.index)
    f['pos']=num/den
    f['width']=(y.h-y.l)*100/y.o
    f['r5']=(y.c-y.o)*100/y.o
    f['r60']=(y.c/y.o.shift(11)-1)*100
    f['btc']=(btc.c/btc.o.shift(11)-1)*100
    f['base']=baseline/(2*K)
    f['q']=y.q/K
    f['ratio']=y.q*2/f.base/(2*K)
    f['upflow']=np.sign(y.b*2-y.q)
    f['buy_share']=y.b/y.q
    f['spot']=np.nan
    f['spot_side']=np.nan
    if spot is not None:
        sm=np.r_[np.zeros(12),med2(spot.q)[:-1]]
        f['spot']=2*spot.q/np.where(sm>0,sm,np.nan)
        f['spot_side']=np.sign(2*spot.b-spot.q)
    f['quiet']=500*abs(y.c-y.o)<=y.o
    f['close']=y.c/K
    f['lo']=y.l.rolling(12).min()/K
    f['hi']=y.h.rolling(12).max()/K
    f['minute']=np.arange(1,len(y)+1)*5
    f['time_ok']=(f.minute>=1440)&(f.minute%1440<=1378)&(f.minute<len(x))
    f['eligible']=f.time_ok&liquid&(y.q>=100_000*K)&(baseline>0)&((y.h-y.l)*100<y.o)
    f['narrow']=f.eligible&(y.q>=baseline)
    low=(den>0)&(num*4<=den)
    f['candidate']=f.narrow&low
    f['control']=f.eligible&low&(8*y.q>=3*baseline)&(4*y.q<=3*baseline)
    return f


def spaced(f):
    out=[]
    for i in np.flatnonzero(f.candidate):
        if not out or i-out[-1]>=12:
            out.append(i)
    return np.array(out,dtype=int)


def match(f,signals):
    # All nearest-neighbour search uses covariates only. No trade outcomes.
    pool=defaultdict(list)
    for i in np.flatnonzero(f.control):
        pool[f.index[i].day].append(i)
    used=[]
    z=f[['pos','width','r60','btc']].to_numpy().copy()
    z[:,0]*=4
    z=np.column_stack([z,np.log(f.base.to_numpy().clip(1e-10))])
    result={}
    for i in signals:
        choices=[j for j in pool[f.index[i].day] if abs(i-j)>=12 and
                 all(abs(j-k)>=12 for k in used if abs(k-i)<=300)]
        if choices:
            distance=np.abs(z[choices]-z[i]).sum(axis=1)
            j=choices[np.argmin(distance)]
            result[i]=j
            used.append(j)
    return result


def outcome(x,minute):
    at=int(minute)+1
    price=x.o.iloc[at]
    out={'entry':price/K}
    for n in (30,60):
        end=x.o.iloc[at+n]
        r=end/price
        out[f'g{n}']=100*(r-1)
        out[f'net{n}']=100*(r-1)-.04*(1+r)
        out[f'cat{n}']=int(200*end>=201*price)-int(200*end<=199*price)
        h=x.h.values[at:at+n]
        l=x.l.values[at:at+n]
        u=np.flatnonzero(200*h>=201*price)
        d=np.flatnonzero(200*l<=199*price)
        up=u[0] if u.size else n
        down=d[0] if d.size else n
        out[f'first{n}']='none' if up==down==n else 'both' if up==down else 'up' if up<down else 'down'
        out[f'max{n}']=100*(max(h)/price-1)
        out[f'min{n}']=100*(min(l)/price-1)
    return out


def run():
    allrows=[]
    counts=[]
    for m in MONTHS:
        btc=blocks(bars('um','BTC',m))
        for s in ALTS:
            x=bars('um',s,m)
            spot=bars('spot',s,m) if path('spot',s,m).is_file() else None
            f=features(x,btc,spot)
            signals=spaced(f)
            pairs=match(f,signals)
            assert not (f.candidate&f.control).any()
            assert (np.diff(signals)>=12).all() and (np.diff(sorted(pairs.values()))>=12).all()
            counts.append(dict(symbol=s,month=m,**{k:int(f[k].sum()) for k in
                    ['time_ok','eligible','narrow','candidate','control']},signals=len(signals),matched=len(pairs)))
            def row(i):
                return dict(time=f.index[i],**f.iloc[i].to_dict(),**outcome(x,f.minute.iloc[i]))
            for i in signals:
                a=dict(symbol=s,month=m,**row(i))
                if i in pairs:
                    j=pairs[i]
                    assert abs(i-j)>=12 and f.index[i].day==f.index[j].day and f.control.iloc[j]
                    a.update({'ref_'+k:v for k,v in row(j).items()})
                allrows.append(a)
            print(m,s,len(signals),len(pairs),flush=True)
    pd.DataFrame(allrows).sort_values(['time','symbol']).to_csv('events.csv',index=False)
    pd.DataFrame(counts).to_csv('coverage.csv',index=False)


if __name__=='__main__':
    run()

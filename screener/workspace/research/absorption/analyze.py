"""HQ-ABSORB. UTC. Features use observations available by right edge T only."""
from pathlib import Path
import hashlib,sys
import numpy as np
import pandas as pd
E=Path('../early_volume')
if not E.exists():E=Path('../early')
M=pd.Timedelta(minutes=1)
D='2026-12-21'
def read(path,**kwargs):
    if not path.exists():return None
    check=Path(str(path)+'.CHECKSUM')
    if not check.exists():return None
    assert hashlib.sha256(path.read_bytes()).hexdigest()==check.read_text().split()[0]
    return pd.read_csv(path,**kwargs)

def bars(s,d,market):
    spot=market=='spot'
    i=5 if spot else 1
    p=(Path('raw') if d==D else E/'cache'/market)/f'{s}USDT-{i}m-{d}.zip'
    x=read(p,header=None,skiprows=int(not spot),usecols=[0,1,2,3,4,6,7,10])
    if x is None:return
    unit=1000 if spot else 1
    assert (x[6]-x[0]+1==i*60000*unit).all()
    x.index=pd.to_datetime(x[0],unit='us' if spot else 'ms',utc=True)+i*M
    assert x.index.is_unique and x.index.is_monotonic_increasing and (x[7]>=x[10]).all()
    x.columns=['start','o','h','l','c','end','q','b']
    return x

def feature(y,z,t):
    # Minute bars indexed by closing boundary. Prior hour ends at t-5.
    a=y.loc[t-64*M:t]
    assert len(a)==65 and (a.index[1:]-a.index[:-1]==M).all()
    lo=a.l.iloc[:-5].min()
    v=a.tail(5)
    q=v.q.sum()
    delta=2*v.b.sum()-q
    n=int((2*v.b<v.q).sum())
    o,c=v.o.iloc[0],v.c.iloc[-1]
    r=100*(c/o-1)
    h=delta<0 and n>=3 and abs(r)<=.2+1e-10 and c>=lo
    row=dict(sell=delta<0,sellmin=n,fd=100*delta/q,r=r,held=c>=lo,sweep=v.l.min()<lo<=c,
             proxy=h,sd=np.nan,sratio=np.nan,fx=q/np.median(a.q.iloc[:-5].values.reshape(12,5).sum(axis=1)))
    if z is not None and t in z.index and z.at[t,'q']>0:
        row['sd']=100*(2*z.at[t,'b']/z.at[t,'q']-1)
        pre=z.loc[t-60*M:t-5*M,'q']
        if len(pre)==12 and pre.median()>0:row['sratio']=z.at[t,'q']/pre.median()
    # Secondary specification by Svetochka, evaluated separately.
    prev=a.iloc[:-5]
    high=prev.h.values.reshape(12,5).max(axis=1)
    low=prev.l.values.reshape(12,5).min(axis=1)
    typical=np.median(100*(high-low)/prev.o.values[::5])
    move=100*(c/prev.c.iloc[-1]-1)
    row.update(refmove=move,typical=typical,sv=delta/q<=-.1+1e-12 and move>=-.25*typical-1e-10,
               held5=v.c.min()>=lo)
    return row

def data(s,d,k):
    p=Path('raw')/f'{s}USDT-{k}-{d}.zip'
    if not p.exists():p=Path('../study/cache')/p.name
    x=read(p)
    if x is None:return
    if k=='metrics':
        assert x.symbol.eq(s+'USDT').all()
        x.index=pd.to_datetime(x.create_time,utc=True)
        return x.loc[~x.index.duplicated(False),'sum_open_interest']
    x=x[x.percentage.abs().isin([.2,1])].copy()
    x['ts']=pd.to_datetime(x.timestamp,utc=True)
    x=x[~x.duplicated(['ts','percentage'],False)]
    return x.pivot(index='ts',columns='percentage',values='notional').sort_index()

def attach(oi,book,t):
    a,b=(oi.get(t-i*M,np.nan) if oi is not None else np.nan for i in (10,5))
    row={'oi':100*(b/a-1) if a>0 and b>0 else np.nan}
    for w,k in ((.2,'n'),(1.,'w')):
        row.update({k+x:np.nan for x in ['share','growth','age','preage','ok']})
        if book is None or -w not in book or w not in book:continue
        times=[t-5*M,t]
        idx=book.index.searchsorted(times,side='left')-1
        if idx.min()<0:continue
        ages=[(v-book.index[j]).total_seconds() for v,j in zip(times,idx)]
        if min(ages)<=0 or max(ages)>90:continue
        p=book[-w].iat[idx[0]]
        b=book[-w].iat[idx[1]]
        a=book[w].iat[idx[1]]
        if not (p>0 and b>=0 and a>=0 and b+a>0):continue
        row.update({k+'share':100*b/(b+a),k+'growth':100*(b/p-1),k+'age':ages[1],k+'preage':ages[0],k+'ok':int(b>a and b>p)})
    return row

def main(dec):
    if dec:
        x=pd.read_csv('dates.txt',sep=' ',names=['symbol','hh'])
        x=x.merge(pd.read_csv('previous.txt',sep=' ',names=['symbol','hh','old30','old60']),how='left',validate='1:1')
        x['time']=pd.to_datetime(D+' '+x.hh,utc=True)
        x['month']=D
    else:
        x=pd.read_csv(E/'events.csv',usecols=['symbol','time','month','buy_share','r5','spot_side','ratio','net30','net60'])
        x=x.merge(pd.read_csv(E/'prior.csv'),validate='1:1',on=['symbol','time'])
        x['time']=pd.to_datetime(x.time,utc=True)
        assert len(x)==5163 and x.strict.sum()==866
    x['day']=x.time.dt.strftime('%Y-%m-%d')
    rows={}
    for (s,m),g in x.groupby(['symbol','month']):
        y=bars(s,m,'um')
        z=bars(s,m,'spot')
        for d,part in g.groupby('day'):
            oi=data(s,d,'metrics')
            book=data(s,d,'bookDepth')
            for i,t in part.time.items():
                row=feature(y,z,t)
                row.update(attach(oi,book,t))
                if dec:
                    for n in [30,60]:
                        end=t+n*M
                        row['gross'+str(n)]=100*(y.c.get(end,np.nan)/y.at[t,'c']-1)
                rows[i]=row
    x=x.join(pd.DataFrame.from_dict(rows,orient='index'))
    if dec:
        assert len(x)==45 and x.symbol.nunique()==37
        for n in ['30','60']:
            print('max abs diff',n,(x['gross'+n]-x['old'+n]).abs().max())
    else:
        assert np.allclose(x.fd,200*x.buy_share-100) and np.allclose(x.r,x.r5)
        assert np.allclose(x.fx,x.ratio)
        assert (np.sign(x.sd)==x.spot_side).all()
    print(x[['fd','sd','oi','nok','wok']].count())
    x.to_csv('dec.csv' if dec else 'historical.csv',index=False)
if __name__=='__main__':main('dec' in sys.argv)

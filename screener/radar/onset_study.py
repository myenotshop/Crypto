"""SCR-006. Offline only. Usage: python onset_study.py PATH_TO_SCR005_DATA EMPTY_OUTPUT"""
import hashlib, json, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
import numpy as np

MIN=60000
BEGIN=1759276800000 # 2025-10-01 UTC
END=BEGIN+31*1440*MIN
FILES=('2025-09-30','2025-10','2025-11-01')
INDEX=np.arange(BEGIN-100*MIN,END+7*MIN,MIN)
def checked(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError('Wrong SHA-256 '+str(path))
    return path
def load(s):
    frames=[]
    for label in FILES:
        file=s+'-1m-'+label+'.zip'
        z=checked(base/file,manifest[file])
        df=pd.read_csv(z,usecols=['open_time','open','high','low','close','quote_volume','close_time'])
        if not (df.close_time==df.open_time+MIN-1).all() or (df.open_time%MIN).any():
            raise ValueError('clock '+s)
        frames.append(df)
    f=pd.concat(frames).set_index('open_time').reindex(INDEX)
    valid=(f.low>0)&(f.low<=f.open)&(f.low<=f.close)&(f.high>=f.open)&(f.high>=f.close)&(f.quote_volume>=0)
    return f.where(valid)
def init(folder):
    global base,manifest,btc
    base=Path(folder)
    manifest=json.loads(checked(base/'manifest.json','31e65a8d6911353790dbcfb695362c7425cb95cbb1acbba5626dffd2497d97d4').read_text())
    btc=load('BTCUSDT').close
def signals(v):
    base=v.shift(1).rolling(60).median()
    five=v.rolling(5).sum()
    norm=pd.Series(index=v.index,dtype=float)
    for i in range(5):
        norm.iloc[i::5]=five.iloc[i::5].shift(1).rolling(12).median()
    hot=(v>=25000)&(v>=3*base)&(base>0)
    strong=((v>=1.5*base).astype(int)+(v.shift(1)>=1.5*base).astype(int)+(v.shift(2)>=1.5*base).astype(int))>=2
    active=(base>0)&strong&(five>=100000)&(norm>0)&(five>=2*norm)
    live=hot|active
    ready=((base>0)&(norm>0)).rolling(31).min().eq(1)
    quiet=live.shift(1).rolling(30).sum().eq(0)
    previous=live.shift(1).rolling(5).sum().eq(0)
    early=ready&quiet&~live&(v>v.shift(1))&(v>=15000)&(v>=1.5*base)
    two=early&(v.shift(1)>=1.5*base.shift(1))
    one=early&~two
    return dict(first=ready&quiet&live,repeat=ready&~quiet&previous&live,
                build=two&~two.shift(1,fill_value=False),single=one&~one.shift(1,fill_value=False)),live
def weak_at(c,ix):
    # Compute aligned Pearson on short windows without cancellation in rolling variances.
    a=c.pct_change(fill_method=None).to_numpy()
    b=btc.pct_change(fill_method=None).to_numpy()
    indexes=ix[:,None]+np.arange(-59,1)
    x=a[indexes]; y=b[indexes]
    def rho(x,y):
        u=x-x.mean(axis=1,keepdims=True);v=y-y.mean(axis=1,keepdims=True)
        xx=(u*u).sum(axis=1);yy=(v*v).sum(axis=1)
        return np.divide((u*v).sum(axis=1),np.sqrt(xx*yy),out=np.full(len(xx),np.nan),where=(xx>=1e-18)&(yy>=1e-18))
    return ((np.abs(rho(x,y))<.35)&(np.abs(rho(x[:,-15:],y[:,-15:]))<.50)&
            (np.abs(rho(x,b[indexes-1]))<.45)&(np.max(np.abs(y),axis=1)>=.0005)&((x[:,-15:]!=0).sum(axis=1)>=8))
def process(sym):
    f=load(sym)
    masks,live=signals(f.quote_volume)
    valid=f.close.rolling(95).count().eq(95)&btc.rolling(95).count().eq(95)
    on=(INDEX+MIN>=BEGIN)&(INDEX+MIN<END)
    parts=[]
    for kind,mask in masks.items():
        ix=np.flatnonzero(mask&valid&on)
        if len(ix)==0:continue
        weak=weak_at(f.close,ix)
        t=INDEX[ix]+MIN
        ok=f.close.rolling(6).count().to_numpy()[ix+6]==6
        entry=f.open.to_numpy()[ix+2]
        hi=f.high.rolling(5).max().to_numpy()[ix+6]
        lo=f.low.rolling(5).min().to_numpy()[ix+6]
        swing=100*np.maximum(hi/entry-1,1-lo/entry)
        next3=live.rolling(3).max().to_numpy()[ix+3]
        # Include exact decimal 0.5% moves despite binary rounding at the boundary.
        moves=(swing>=.5)|np.isclose(swing,.5,rtol=0,atol=1e-12)
        early=kind in ('build','single')
        outcome=next3 if early else moves
        if early:ok=f.close.rolling(3).count().to_numpy()[ix+3]==3
        parts.append(pd.DataFrame(dict(symbol=sym,T=t,day=(t-BEGIN)//(1440*MIN)+1,kind=kind,weak=weak,
                         result=np.where(ok,outcome,np.nan),swing=swing)))
    return pd.concat(parts,ignore_index=True) if parts else None
def summary(df):
    def stats(x):
        a=x.result.dropna()
        return dict(n=len(a),symbols=int(x.symbol.nunique()),missing=int(x.result.isna().sum()),hits=int(a.sum()),
                    pct=round(100*float(a.mean()),3) if len(a) else None,median_swing=round(float(x.swing.median()),5) if x.swing.notna().any() else None)
    out={}
    for scope,sub in [('all',df),('weak',df[df.weak]),('weak_no_stress',df[df.weak&~df.day.isin([10,11])])]:
        out[scope]={k:stats(g) for k,g in sub.groupby('kind')}
        days=sub.groupby(['day','kind']).result.mean().unstack()
        for a,b in [('build','single'),('first','repeat')]:
            diff=(days[a]-days[b]).dropna()
            out[scope][a+'_above_'+b]=dict(days=len(diff),above=int((diff>0).sum()))
    return out
if __name__=='__main__':
    folder,out=map(Path,sys.argv[1:]); out.mkdir(parents=True,exist_ok=False)
    selection=json.loads(checked(folder/'selection.json','b1aee69b843d1c13e978b6eac803843bfd588cebce99f77b6269e0301d7f0f23').read_text())
    symbols=[s for s in selection['symbols'] if s!='BTCUSDT']
    with ProcessPoolExecutor(5,initializer=init,initargs=(folder,)) as pool:
        tables=[]
        for i,df in enumerate(pool.map(process,symbols),1):
            if df is not None:tables.append(df)
            if i%100==0:print(i,flush=True)
    data=pd.concat(tables,ignore_index=True)
    result=summary(data)
    (out/'stats.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result),flush=True)
    data.to_csv(out/'events.csv.gz',index=False)

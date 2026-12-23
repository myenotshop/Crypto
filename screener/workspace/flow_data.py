"""Prepare historical features, without deriving labels. Run with assertions enabled."""
from pathlib import Path
import numpy as np,pandas as pd,sys,json,hashlib
M=60000
def verify(p):
    sha=hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha==Path(str(p)+'.CHECKSUM').read_text().split()[0],p
    return sha
def bars(p,spot):
    verify(p)
    a=pd.read_csv(p,header=None,skiprows=0 if spot else 1,usecols=[0,1,2,3,4,6,7,10])
    scale=1000 if spot else 1
    assert ((a[6]-a[0]+1)==M*(5 if spot else 1)*scale).all()
    assert (a[0]%scale==0).all()
    a[0]//=scale
    assert (a[7]>=a[10]).all() and (a[10]>=0).all()
    return a
def prepare(study,spot,dest):
    root=study/'cache'
    duration=pd.date_range('2025-05-01','2025-06-30',tz='UTC')
    start=duration[0].value//1000000
    times=start+np.arange(len(duration)*1440)*M
    dest.mkdir(exist_ok=True,parents=True)
    for coin in ['BTC','ETH','SOL','XRP','DOGE','LINK']:
        s=coin+'USDT'
        a=pd.concat([bars(root/f'{s}-1m-2025-0{i}.zip',False) for i in [5,6]],ignore_index=True)
        assert np.array_equal(a[0],times)
        raw=a[[0,1,2,3,4,7,10]].values.tolist()
        for bar in raw:bar[0]=int(bar[0])
        data=dict(coin=s,rows=raw,spot={},oi={},tape={})
        if coin!='BTC':
            for i in [5,6]:
                z=bars(spot/f'{s}-5m-2025-0{i}.zip',True)
                assert z[0].is_unique and (z[0]%(5*M)==0).all()
                for t,q,b in z[[0,7,10]].values:data['spot'][int(t)+5*M]=[q,b]
            oi=[];dropped=0
            for i,dt in enumerate(duration):
                day=dt.strftime('%Y-%m-%d')
                p=root/f'{s}-metrics-{day}.zip'
                verify(p)
                x=pd.read_csv(p)
                assert x.symbol.eq(s).all()
                oi.append(x)
                p=root/f'{s}-aggTrades-{day}.zip'
                sha=verify(p)
                with np.load(study/'minutes'/(p.stem+'.npz')) as npz:
                    assert npz['sha'].item()==sha and npz['gaps'].item()==0
                    assert npz['start'].item()==times[1440*i]
                    z=npz['z']
                assert z.shape==(1440,7) and np.isfinite(z).all()
                # Do not infer a side when the tape and kline turnover disagree.
                for j in range(4,1440,5):
                    k=i*1440+j
                    if not np.allclose(z[j,1:3],raw[k][5:7],rtol=1e-5,atol=.01):
                        dropped+=1
                        continue
                    if z[j,5]>0:data['tape'][int(times[k])+M]=[z[j,4],z[j,5]]
            x=pd.concat(oi,ignore_index=True)
            x=x.loc[~x.create_time.duplicated(False)]
            for t,v in zip(pd.to_datetime(x.create_time,utc=True),x.sum_open_interest):
                if t.value%(300000*1000000)==0 and np.isfinite(v) and v>0:
                    data['oi'][t.value//1000000]=v
            print(s,'tape',len(data['tape']),'inconsistent',dropped,'spot',len(data['spot']),'oi',len(data['oi']),flush=True)
        (dest/(s+'.json')).write_text(json.dumps(data,allow_nan=False,separators=(',',':')))
if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    prepare(*map(Path,sys.argv[1:]))

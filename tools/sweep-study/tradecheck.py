from flow_real import read
from fetch_open import COINS,verified,link
import pandas as pd,numpy as np,json
DAY="2025-09-14"
def check(s):
    path=verified(link(s,'trades',DAY))
    t0=int(pd.Timestamp(DAY,tz='UTC').timestamp()*1000)
    res=np.zeros((1440,4))
    last=t0
    for d in pd.read_csv(path,chunksize=150000):
        assert d.is_buyer_maker.dtype==bool and d.time.is_monotonic_increasing and d.time.iloc[0]>=last
        last=d.time.iloc[-1]
        k=(d.time.to_numpy()-t0)//60000
        assert k.min()>=0 and k.max()<1440
        q=(d.price*d.qty).to_numpy()
        buy=~d.is_buyer_maker.to_numpy()
        for j,w in enumerate((None,q,q*buy,q*(~buy))):
            res[:,j]+=np.bincount(k,weights=w,minlength=1440)
    market=read(s)[0]
    z=market[(market.open_time>=t0)&(market.open_time<t0+86400000)]
    truth=z[['count','quote_volume','taker_buy_quote_volume']].to_numpy()
    err=np.abs(res-np.column_stack((truth,truth[:,1]-truth[:,2])))
    bad=err>np.array([0,.01,.01,.01])
    return dict(trades=int(res[:,0].sum()),max_abs=err.max(0).tolist(),minutes_different=bad.sum(0).tolist(),
                bad_minutes=int(bad.any(1).sum()))
if __name__=='__main__':
    result={}
    for s in COINS:
        result[s]=check(s)
        print(s,result[s],flush=True)
    open('validation.json','w').write(json.dumps(result,indent=2))

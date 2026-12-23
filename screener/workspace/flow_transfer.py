"""Fixed June transfer cohort. No tape coverage. Reuse the original simulation unchanged."""
import pandas as pd,numpy as np,json,subprocess,sys
from pathlib import Path
from flow_data import bars,verify,M
root,early,metrics=map(Path,sys.argv[1:])
assets='ADA APT ARB AVAX BNB LTC NEAR OP SUI WIF'.split()
dest=root/'transfer'
dest.mkdir(exist_ok=True)
start=pd.Timestamp('2025-06-01',tz='UTC')
times=start.value//1000000+np.arange(30*1440)*M
for coin in ['BTC']+assets:
    s=coin+'USDT'
    a=bars(early/'um'/f'{s}-1m-2025-06.zip',False)
    assert np.array_equal(a[0],times)
    raw=a[[0,1,2,3,4,7,10]].values.tolist()
    for r in raw:r[0]=int(r[0])
    data=dict(coin=s,rows=raw,spot={},oi={},tape={})
    if coin!='BTC':
        z=bars(early/'spot'/f'{s}-5m-2025-06.zip',True)
        assert z[0].is_unique and (z[0]%(5*M)==0).all()
        for t,q,b in z[[0,7,10]].values:data['spot'][int(t)+5*M]=[q,b]
        oi=[]
        for p in sorted(metrics.glob(f'{s}-metrics-2025-06-*.zip')):
            verify(p)
            x=pd.read_csv(p)
            assert x.symbol.eq(s).all()
            oi.append(x)
        x=pd.concat(oi,ignore_index=True)
        x=x.loc[~x.create_time.duplicated(False)]
        for t,v in zip(pd.to_datetime(x.create_time,utc=True),x.sum_open_interest):
            if t.value%(300000*1000000)==0 and np.isfinite(v) and v>0:
                data['oi'][t.value//1000000]=v
    (dest/(s+'.json')).write_text(json.dumps(data,allow_nan=False,separators=(',',':')))
subprocess.run(['node','flow_replay.js',str(dest),*assets],check=True)
d=pd.DataFrame(json.loads((root/'events.json').read_text()))
train=d[d['T']+30*M<=times[0]]
test=pd.DataFrame(json.loads((dest/'events.json').read_text()))
assert not set(train.coin)&set(test.coin)
print('Original May train. June transfer assets',assets,flush=True)
test['tape']=test.tape.astype(float)
combined=pd.concat([train,test],ignore_index=True)
(dest/'transfer.json').write_text(combined.to_json(orient='records',double_precision=15))
subprocess.run([sys.executable,'flow_compare.py',str(dest),'transfer'],check=True)

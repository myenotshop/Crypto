"""Paired Brier deltas on the later month. No leaderboard or threshold search."""
from pathlib import Path
import json,sys
import pandas as pd,numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
path=Path(sys.argv[1])
transfer='transfer' in sys.argv[2:]
df=pd.DataFrame(json.loads((path/('transfer.json' if transfer else 'events.json')).read_text()))
df['t']=pd.to_datetime(df['T'],unit='ms',utc=True)
df['date']=df.t.dt.floor('D')
df=df[~df.overlap].copy()
assert df.groupby('coin')['T'].diff().dropna().min()>=1800000
print('All non-overlapping',df.label.value_counts().to_dict())
# Do not train on any May label whose outcome could cross into June.
cut=pd.Timestamp('2025-06-01',tz='UTC')
df=df[(df.t+pd.Timedelta(minutes=30)<=cut)|(df.t>=cut)]
df=df[df.label.isin(['false','extended','unresolved'])].copy()
df['y']=(df.label=='false').astype(int)
X=['exit','width','btc','side','risk']
features=['tape','cvd','spot','oi']
print('Missing',df[features].isna().sum().to_dict())
def compare(name,d,extra):
    d=d.dropna(subset=X+['volume']+extra)
    train=d[d.t<cut]
    test=d[d.t>=cut]
    print(name,'May/June',len(train),len(test),'June labels',test.label.value_counts().to_dict(),'days',test.date.nunique())
    def score(keys):
        fit=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=2000))
        fit.fit(train[keys],train.y)
        pred=fit.predict_proba(test[keys])[:,1]
        return pd.Series((pred-test.y.values)**2,index=test.index)
    def report(tag,ref,z):
        g=(ref-z).groupby(test.date).agg(['sum','size']).to_numpy()
        w=np.random.default_rng(231226).multinomial(len(g),np.ones(len(g))/len(g),10000)
        s=w@g
        lo,hi=np.quantile(s[:,0]/s[:,1],[.025,.975])
        print('%-12s %.6f gain %+.6f [%+.6f,%+.6f]'%(tag,z.mean(),(ref-z).mean(),lo,hi))
    base=score(X);ref=score(X+['volume'])
    print('constant from May',round(train.y.mean(),5),'Brier',round(((test.y-train.y.mean())**2).mean(),6))
    print('price',round(base.mean(),6))
    report('volume',base,ref)
    for k in extra:report(k,ref,score(X+['volume',k]))
    if len(extra)>1:
        z=score(X+['volume']+extra)
        report('joint',ref,z)
        report('joint-price',base,z)
        for key in sorted(test.coin.unique()):
            mask=test.coin!=key
            print('June excluding',key,round((ref-z)[mask].mean(),6))
if transfer:
    print('June only',df[df.t>=cut].groupby('coin').y.agg(['count','sum']).to_string())
    compare('transfer',df,['cvd','spot','oi'])
    may=df.loc[df.t<cut,'oi']
    within=df.oi.between(may.min(),may.max())
    print('OI outside May range in June',int(((df.t>=cut)&~within&df.oi.notna()).sum()))
    compare('post-hoc transfer inside May OI range',df[within],['cvd','spot','oi'])
    compare('transfer-resolved',df[df.label!='unresolved'],['cvd','spot','oi'])
    sys.exit(0)
compare('primary',df,features)
compare('resolved',df[df.label!='unresolved'],features)
compare('sensitivity, no tape requirement',df,['cvd','spot','oi'])

import numpy as np
import pandas as pd

DAYS = pd.DatetimeIndex([d for d in pd.date_range('2025-05-02','2025-06-30') if d.day!=1])
def load():
    x=pd.read_csv('events.csv',parse_dates=['time','ref_time'])
    x['day']=x.time.dt.tz_localize(None).dt.floor('D')
    x['spot2']=x.spot.ge(2)
    x['buy']=x.upflow.gt(0)
    return x


def interval(z,cols):
    d=z.groupby('day')[cols].sum().reindex(DAYS,fill_value=0)
    n=z.groupby('day').size().reindex(DAYS,fill_value=0)
    idx=np.random.default_rng(23122026).integers(0,len(DAYS),(5000,len(DAYS)))
    y=d.to_numpy()[idx].sum(axis=1)/n.to_numpy()[idx].sum(axis=1)[:,None]
    return np.percentile(y,[2.5,97.5],axis=0).T


def summarize(g):
    q=g.dropna(subset=['ref_time']).copy()
    out={'n':len(g),'matched':len(q)}
    for t in ('30','60'):
        out['gross'+t]=q['g'+t].mean()
        out['ref'+t]=q['ref_g'+t].mean()
        out['net'+t]=q['net'+t].mean()
        out['diff'+t]=(q['net'+t]-q['ref_net'+t]).mean()
        out['up'+t]=(q['cat'+t]==1).mean()*100
        out['flat'+t]=(q['cat'+t]==0).mean()*100
        out['down'+t]=(q['cat'+t]==-1).mean()*100
    return pd.Series(out)


if __name__=='__main__':
    x=load()
    c=pd.read_csv('coverage.csv')
    print(c.sum(numeric_only=True))
    z=x.dropna(subset=['ref_time']).copy()
    print('ALL',x[['g30','net30','g60','net60']].mean().to_dict())
    print(pd.DataFrame({k:summarize(g) for k,g in [('all',x),*x.groupby('month'),('quiet',x[x.quiet]),('spot',x[x.spot2])]}).T.round(4).to_string())
    print(x.groupby(['buy','spot2']).apply(summarize,include_groups=False).round(4).to_string())
    print('missing',x.spot.isna().sum(),'zero',x.upflow.eq(0).sum())
    print(x.groupby('symbol').apply(summarize,include_groups=False)[['n','matched','gross30','net30','diff30','gross60','diff60']].round(3))
    for t in ('30','60'):
        z['d']=z['net'+t]-z['ref_net'+t]
        z['absdiff']=abs(z['g'+t])-abs(z['ref_g'+t])
        z['hit']=(z['cat'+t]==1).astype(int)-(z['ref_cat'+t]==1).astype(int)
        print(t,'diff / net / absdiff / up diff',interval(z,['d','net'+t,'absdiff','hit']).round(5))
        for k in ['', 'ref_']:
            print(k,z[k+'cat'+t].value_counts().to_dict(),z[k+'first'+t].value_counts().to_dict(),abs(z[k+'g'+t]).mean())
    print('balance')
    for k in ['pos','width','r60','btc','base','r5','ratio']:
        print(k,round(z[k].mean(),5),round(z['ref_'+k].mean(),5))
    print('spot cross')
    print(x.groupby(['month','spot2','buy']).apply(summarize,include_groups=False)[['matched','net30','diff30','net60','diff60']].round(4))

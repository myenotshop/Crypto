"""Diagnostic (post hoc) on the subsample that closed back inside within 5 min."""
from flow_compare import load,results,Path,np,pd,json
from flow_real import read,COINS,START,M
from collections import Counter
def clean(d):
    audit=json.loads(Path('flow_audit.json').read_text())
    rejected={(s,x[0]) for s,a in audit['issues'].items() for x in a['affected']}
    return d.loc[(d.returned==1)&np.array([(row.symbol,row.stamp) not in rejected for row in d.itertuples()])].copy()

def contrast(r,indicator):
    y=(r.outcome0=='follow').astype(int)-(r.outcome0=='fade').astype(int)
    days=(pd.to_datetime(r.date)-pd.Timestamp('2025-06-01')).dt.days.to_numpy()
    rng=np.random.default_rng(2712)
    idx=((rng.integers(183,size=(4000,27,1))+np.arange(7))%183).reshape(4000,-1)[:,:183]
    def resample(group):
        mask=(indicator==group)&(y!=0)
        n=np.bincount(days[mask],minlength=183)[idx].sum(1)
        k=np.bincount(days[mask&(y==1)],minlength=183)[idx].sum(1)
        return k/np.maximum(n,1),n>0,float((y[mask]==1).mean())
    s,ok1,r1=resample(1)
    w,ok2,r2=resample(-1)
    return dict(diff=r1-r2,ci=np.quantile((s-w)[ok1&ok2],[.025,.975]).tolist(),draws=int(sum(ok1&ok2)))

def group(r):
    return dict(n=len(r),first=dict(Counter(r.outcome0)),days=int(r.date.nunique()),
                follow=results(r,-np.ones(len(r))),fade=results(r,np.ones(len(r))))
def report(r):
    flag=r.z.notna().astype(int)-(r.bq<1).astype(int)
    out=dict(all=group(r),stable=group(r[flag==1]),weak=group(r[flag==-1]),skip=group(r[flag==0]),
             contrast=contrast(r,flag),combined=results(r,-flag))
    out['month']={m:dict(n=int((flag.loc[g.index]!=0).sum()),net=results(g,-flag.loc[g.index])['net_trade']) for m,g in r.groupby('month')}
    out['half']={str(k):results(g,-flag.loc[g.index]) for k,g in r.groupby(r.month<'2025-09')}
    out['by_side']={str(k):results(g,-flag.loc[g.index]) for k,g in r.groupby('side')}
    return out
if __name__=='__main__':
    r=clean(load()[0])
    out=report(r)
    Path('returns.json').write_text(json.dumps(out,indent=2,allow_nan=False))
    print({k:out[k]['first'] for k in ('stable','weak','skip','all')})
    for k in ('contrast','half','by_side','month'):print(k,out[k])

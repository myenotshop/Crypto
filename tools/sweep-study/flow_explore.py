"""Exploratory diagnostics chosen AFTER review of the registered pilot. Not validation."""
import json
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from flow_compare import load, ci, results, COINS, Counter, Path

def describe(g):
    x=np.ones(len(g))
    return dict(first=dict(Counter(g.outcome0)),follow=results(g,-x),fade=results(g,x),
        months=(g.groupby('month').follow0.mean()-12).to_dict(),coins=(g.groupby('symbol').follow0.mean()-12).to_dict(),
        days=int(g.date.nunique()),below=int((g.side<0).sum()),back=int(g.returned.sum()))

def flags_test(d):
    # Complementary tests on the same known months. Match first two minutes by early activity.
    price=COINS+['side','hr1','hr2','vol','depth','close','returned','ad','md','bd']
    base=price+['av','mv','bv']
    specs={'base':base,'total':base+['stable_total','thin_total'],
           'flags':base+['stable','weak'],'joint':base+['stable_total','thin_total','stable','weak']}
    parts=[]
    for month in ['2025-08','2025-09','2025-10','2025-11']:
        cut=pd.Timestamp(month+'-01',tz='UTC').value//10**6
        tr=d[d.stamp+366*60000<=cut]
        te=d[d.month==month].copy()
        labels=['fade','follow','both','neither']
        y=(te.outcome0.to_numpy()[:,None]==np.array(labels)).astype(float)
        for name,cols in specs.items():
            model=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=2000,tol=1e-8))
            model.fit(tr[cols],tr.outcome0)
            p=pd.DataFrame(model.predict_proba(te[cols]),columns=model.classes_).reindex(columns=labels,fill_value=0)
            te['loss_'+name]=np.sum((y-p.to_numpy())**2,axis=1)
        parts.append(te)
    s=pd.concat(parts)
    out={k:s['loss_'+k].mean() for k in specs}
    for name,reference in [('flags','base'),('joint','total'),('flags','total')]:
        x=s['loss_'+name]-s['loss_'+reference]
        out[name+'-'+reference]=dict(mean=x.mean(),ci=ci(s,x.to_numpy(),'2025-08-01'),month=x.groupby(s.month).mean().to_dict())
    return out

def analyse(d):
    d['weak']=(d.bq<1).astype(int)
    d['stable']=d.z.notna().astype(int)
    d['stable_total']=((d.av>=2)&(d.bv>=2)&d.bv.div(d.av).between(.8,1.25)).astype(int)
    d['thin_total']=(d.bv<2).astype(int)
    out=dict(flag_model=flags_test(d))
    for flag in ('weak','stable','stable_total','thin_total'):
        chosen=d[d[flag]==1]
        out[flag]=dict(all=describe(chosen),returned=describe(chosen[chosen.returned==1]),
            outside=describe(chosen[chosen.returned==0]),exclude_zero=describe(chosen[chosen.bv>0]),
            late=describe(chosen[chosen.month>='2025-08']))
    for name,g in [('all',d),('return',d[d.returned==1]),('other_return',d[(d.returned==1)&(d.weak==0)&(d.stable==0)]),
                   ('positive_both_slow',d[(d.z>0)&(d.ad>0)&(d.bd>0)]),('positive_both_fast',d[(d.z<0)&(d.ad>0)&(d.bd>0)])]:
        out[name]=describe(g)
    out['returned_z']=pd.crosstab(np.sign(d[d.returned==1].z),d.outcome0).to_dict('index')
    # No trades recorded in either late minute means no execution assumption should be made.
    g=d[d.bv>0]
    pick=g.stable-g.weak
    out['two_flags_sim']=results(g,-pick)
    out['overlap']=pd.crosstab(d.weak,d.thin_total).to_dict('index')
    return out

if __name__=='__main__':
    d,_=load()
    result=analyse(d)
    Path('flow_exploratory.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    print(result['flag_model'])
    for k in ['weak','stable','stable_total','thin_total']:
        for side in ['all','returned','outside','late','exclude_zero']:
            s=result[k][side]
            print(k,side,s['first'],s['days'],*[round(s[p]['net_trade'],2) for p in ('follow','fade')])
    print(result['two_flags_sim'],result['overlap'])

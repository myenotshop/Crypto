"""Freeze both May fits with all four sources observed. Verify serialized predictions."""
import hashlib,json,sys,sklearn
from pathlib import Path
import pandas as pd,numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
X=['exit','width','btc','side','risk','volume']
extra=['tape','cvd','spot','oi']
d=pd.DataFrame(json.loads((Path(sys.argv[1])/'events.json').read_text()))
d=d.loc[~d.overlap&d.label.isin(['extended','false','unresolved'])].dropna(subset=X+extra)
cut=1748736000000
a=d[d['T']+1800000<=cut];b=d[d['T']>=cut]
assert len(a)==238 and len(b)==158
m={'format':'hq-flow-may-1','n':len(a),'sklearn':sklearn.__version__,
   'definition':{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ['flow.js','flow_replay.js','scenario.js','plan-engine.js','flow_data.py']}}
for label,cols in [('priceVolume',X),('all',X+extra)]:
    model=make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=2000))
    model.fit(a[cols],(a.label=='false').astype(int))
    sc,lr=model.steps[0][1],model.steps[1][1]
    w=lr.coef_[0]/sc.scale_
    z={'fields':cols,'weights':w.tolist(),'bias':float(lr.intercept_[0]-w@sc.mean_)}
    m[label]=json.loads(json.dumps(z))
    p=1/(1+np.exp(-(b[cols].values@np.array(m[label]['weights'])+m[label]['bias'])))
    assert np.allclose(p,model.predict_proba(b[cols])[:,1],atol=1e-12,rtol=0)
    print(label,len(p),round(np.mean((p-(b.label=='false').astype(int))**2),6))
Path('flow_frozen.json').write_text(json.dumps(m,indent=2)+'\n')

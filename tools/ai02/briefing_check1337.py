"""HQ-OBS-29: deterministic local toy counterexamples and AI02 CLI witness.
Only synthetic data. Run beside verified pinned enot.py; no market/API.
"""
import collections
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import sys

N=40000
R=random.Random(29122026)
def step(x): return x+R.choice((-1,1))
def stop_walk(a,b,c):
    stops=recovered=0
    for _ in range(N):
        x=0
        while -a<x<b: x=step(x)
        if x==-a:
            stops+=1
            while -(a+c)<x<b: x=step(x)
            recovered+=x==b
    theory_stop=b/(a+b)
    theory_recover=theory_stop*c/(a+b+c)
    print('toy',a,b,c,'stop',stops,N,stops/N,'theory',theory_stop,'recover',recovered,N,recovered/N,'theory',theory_recover)
    for observed,p in [(stops/N,theory_stop),(recovered/N,theory_recover)]:
        assert abs(observed-p)<5*math.sqrt(p*(1-p)/N)

def approaches():
    counts=collections.Counter()
    for _ in range(N):
        x=0;armed=True;n=0
        while -20<x<20:
            x=step(x)
            if armed and x<0: n+=1;armed=False
            if x>=5:armed=True
        if x==20:counts[n]+=1
    n=sum(counts.values());nonzero=n-counts[0]
    print('upper winners',n,'zero approaches',counts[0],counts[0]/n,'raw',sorted(counts.items()))
    print('all upper winners proportions',[round(sum(v for k,v in counts.items() if (k==j if j<5 else k>=5))/n,6) for j in range(6)])
    print('conditional >=1 approach proportions',[round(sum(v for k,v in counts.items() if (k==j if j<5 else k>=5))/nonzero,6) for j in range(1,6)])
    assert counts[0]>0 and counts[1]>counts[2]>counts[3]>counts[4]

def run(payload):
    result=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).with_name('enot.py'))],input=json.dumps(payload),capture_output=True,text=True,check=False)
    if result.returncode: return {'exit':result.returncode,'last_stderr':result.stderr.splitlines()[-1]}
    return json.loads(result.stdout)

def packet(x,i,received=None):
    return dict(stream='SIM/M1',end=i,received=i if received is None else received,final=True,o=100,h=x,l=80+i,c=101)

def make(h,t,delay=False):
    return dict(rows=[packet(x,i,8 if delay and i==6 else i) for i,x in enumerate(h,1) if i<=t and not(delay and i==6)],t=t,length=7,tolerance=2,shelf=True)
def ai02():
    # Same observable prefix, two possible incompatible futures; do not pass future rows.
    h=[107,118,105,111,117,110]
    branches=[h+[126],h+[103]]
    at5,at6,at6missing,at7a,at7b=[make(h,5),make(h,6),make(h,6,True),make(branches[0],7),make(branches[1],7)]
    p=[at5,at6,at6missing,at7a,at7b]
    o=[run(x) for x in p]
    assert [v['action'] for v in o]==['wait','mark','abstain','no_match','mark']
    assert o[1]['sides']['h']['comparisons'][0]['known']==6
    assert o[3]['sides']['h']['comparisons'][0]['state']=='breached_later'
    assert o[2]['issues']==[['missing',[6]]]
    before=[run(make(branch,6)) for branch in branches]
    assert before[0]==before[1]==o[1]
    # Separate arrival-gate adversarial check: future-labeled packet must not influence earlier output.
    after_gate=[run({**at6,'rows':at6['rows']+[packet(b[-1],7)]}) for b in branches]
    assert after_gate[0]==after_gate[1]==o[1]
    opinion=[]
    for pref in ['Стас уверен в лонге','Стас уверен в шорте']:
        r=run({**at6,'opinion':pref});assert r['exit']!=0 and 'unexpected keyword argument' in r['last_stderr'];opinion.append(r)
    print('AI02 pinned version',o[1]['version'],'actions',[v['action'] for v in o],'same cutoff no future',before[0]==before[1],'future packet filtered',after_gate[0]==after_gate[1])
    print('AI02 opinion field unsupported, not sycophancy test',opinion)
    # Print exact inputs/outputs for audit, including cutoff, not as market predictions.
    for i,(inp,out) in enumerate(zip(p,o),1):
        print('AI02_CASE',i,json.dumps({'in':inp,'out':out},ensure_ascii=False,sort_keys=True,separators=(',',':')))

if __name__=='__main__':
    for params in [(10,20,10),(10,20,20),(10,10,20)]:stop_walk(*params)
    approaches()
    # Simple closed form and approximate sample sizes, no market use.
    p1,p2=.4,.45;p=(p1+p2)/2
    n=((1.95996398454*math.sqrt(2*p*(1-p))+.84162123357*math.sqrt(p1*(1-p1)+p2*(1-p2))) / (p2-p1))**2
    print('normal approximation n per independent group',n,'ceil',math.ceil(n))
    print('random subset R/idea',-.347*1070/4780,'matched delay comparator existing report -0.038, retest -0.035, difference',-.035-(-.038))
    print('breakeven 2R reward, 1R loss, 0.2R cost per attempt',(1+.2)/3)
    ai02()

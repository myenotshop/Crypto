"""Predeclared synthetic fixed-claim study. No connection to trading."""
import json
from random import Random
from math import sqrt
from statistics import median
from budget07 import Budget, DeadlineAudit, reset_reference

N=80
SCENES=("stable90","stable80","flip","loss","soften","fade","recover")
DELIVERIES=("time","late","random","hidden")
COHORTS={"fresh":range(41000,43000),"regression":range(31000,31200)}
METHODS=("budget","reset_H50","oracle_budget")

def chance(scene,j):
    return {"stable90":.9,"stable80":.8,"flip":.1,"loss":.5,"soften":.65,
            "fade":.9-.4*min(j,60)/60,"recover":.5 if j<40 else .9}[scene]

def labels(scene,seed):
    rng=Random(f"frozen07/{seed}/A")
    for _ in range(80):rng.random()
    u=[rng.random() for _ in range(N)]
    return [int(v<chance(scene,j)) for j,v in enumerate(u)]

def deliveries(ys,seed,delivery):
    rng=Random(f"brain07-budget/post/{seed}/A")
    times=[]
    for j,y in enumerate(ys):
        u=rng.random()
        if delivery=="late":delay=1+int(u*7)
        elif delivery=="random" and u<.1:delay=None
        elif delivery=="hidden" and not y and u<.45:delay=None
        else:delay=1
        times.append(None if delay is None else j+delay)
    return times

def evaluate(ys,times):
    # Exactly the deterministic fixed-deadline rule; validate equivalence on sample.
    values=[y if t is not None and t<j+5 else None for j,(y,t) in enumerate(zip(ys,times))]
    b=Budget();o=Budget()
    for j,(x,y) in enumerate(zip(values,ys)):
        rb,ro=b.append(j,x),o.append(j,y)
        if rb.mixture>ro.mixture+1e-11*max(1,ro.mixture) or (rb.alert and not ro.alert):
            raise AssertionError("conservative evidence exceeded full oracle")
    def at(index):return None if index is None else index+5
    return {"budget":at(b.first_alert),"reset_H50":at(reset_reference(values)),
            "oracle_budget":at(o.first_alert)},values

def wilson(k,n):
    z=1.96;p=k/n
    m=(p+z*z/(2*n))/(1+z*z/n);h=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/(1+z*z/n)
    return [round(max(0,m-h),6),round(min(1,m+h),6)]

def summary(delays):
    hits=[x for x in delays if x is not None];n=len(delays)
    by30=sum(x<=30 for x in hits)
    return dict(n=n,alarms=len(hits),missed=n-len(hits),alarm_ci95=wilson(len(hits),n),
                by30=by30,by30_ci95=wilson(by30,n),median_tick=median(hits) if hits else None)

def main():
    out={"claim_p0":.8,"alpha":.05,"horizon":80,"grace":5,"cohorts":{}}
    for name,seeds in COHORTS.items():
        cohort={}
        for scene in SCENES:
            lab={s:labels(scene,s) for s in seeds}
            for delivery in DELIVERIES:
                agg={m:[] for m in METHODS};unknown=0
                for k,s in enumerate(seeds):
                    ys=lab[s];times=deliveries(ys,s,delivery)
                    results,values=evaluate(ys,times)
                    if k==0:
                        # Verify fast simulation against actual chronological API, including late and missing.
                        a=DeadlineAudit()
                        for at,j,y in sorted((t,j,y) for j,(y,t) in enumerate(zip(ys,times)) if t is not None):
                            a.receive(j,at,y)
                        a.advance(max(a.clock,84))
                        assert [r.outcome for r in a.budget.history()]==values
                        assert (None if a.budget.first_alert is None else a.budget.first_alert+5)==results["budget"]
                    unknown+=values.count(None)
                    for m in METHODS:agg[m].append(results[m])
                cohort[f"{scene}/{delivery}"]={m:summary(agg[m]) for m in METHODS}
                cohort[f"{scene}/{delivery}"]["unknown"]=unknown
        out["cohorts"][name]=cohort
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=="__main__":main()

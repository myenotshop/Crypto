"""Check independent evidence and predeclared verdict without fetching archives."""
from scan import *
from math import isclose

def verdict():
    data=json.loads((HERE/'summary.json').read_text())
    portfolio=json.loads((HERE/'portfolio.json').read_text())
    pin=json.loads((HERE/'pin.json').read_text())
    check(pin['archives']=='b3f948a54eabaf2880a6653b2997e448a52812d2808e0dba3e35c9ee02c24f44','source pin')
    exact=[
    ('eee850b891ed0175e8be7ce4141f9ddf28d813185f7b09714583fd6ddd463dee',37171,22251,1725,
     -28113.255031,-16984.300007,-138.097863,5156,2656,220,8571.190214,2430.016160,7,110,68),
    ('31d81e327f9331743869ddfbb4a2a5745f11c157c77be1fdc54d080ed748b8c3',38723,23802,1694,
     13631.220810,8478.906244,980.970500,3216,1707,165,8726.497050,2281.852056,8,75,39)]
    out=[]
    for d,p,r in zip(data,portfolio,exact,strict=True):
        check(d['signature']==r[0],'different signal records')
        for j,m in enumerate('BPH'):
            row=d['main'][m]
            check(row['n']==r[1+j] and row['stops']==r[7+j],'counts')
            check(abs(row['gross_sum']-r[4+j])<=0.000001,'gross')
        check(abs(p['final']-r[10])<0.000001 and abs(p['max_drawdown_abs']-r[11])<0.000001,'book')
        check((p['peak_concurrent'],p['touch_without_stop'],p['stops_after_earlier_touch'])==r[12:],'risk')
        check(abs(p['gross']-d['main']['H']['gross_sum']/10)<1e-8,'notional')
        check(p['skips']==0 and p['needs_credit']==0 and p['fees']==round(1.4*p['entries'],2),'settlement')
        check(d['coverage']>=.99 and d['main']['H']['n']>=200 and d['main']['H']['days']>=20,'insufficient')
        lower={key:interval[0] for key,interval in d['ci95'].items()}
        failed=[key for key in lower if lower[key]<=0]
        check(bool(failed)==(d['outcome']=='failed'),'decision')
        out.append(dict(interval_start=p['start'],rejected_by=failed,coverage=d['coverage'],
                        independent_match=True,passed=not failed))
    return dict(periods=out,next_research_criterion_met=all(x['passed'] for x in out),
                real_time_delivery_verified=False,executions_verified=False,entry_allowed=False)
if __name__=='__main__':print(enc(verdict()),end='')

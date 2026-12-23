"""Independent checks and supplemental same-clock sensitivity after primary readout."""
from study_early import *
from report import load,interval
from statistics import median
import math


def audit(x,events):
    prices=x[['o','h','l','c','q','b']].to_numpy()
    def verify_row(a):
        i=int(a.minute)
        past=prices[i-1440:i]
        op5=past[-5,0]
        low=past[-60:,2].min()
        high=past[-60:,1].max()
        last=past[-1,3]
        blocks_q=[int(past[j:j+5,4].sum()) for j in range(1375,1440,5)]
        m=median(blocks_q[:-1])
        assert 4*(last-low)<=high-low and high>low
        assert sum(map(int,past[:,4]))>=10**7*K
        assert 100*(past[-5:,1].max()-past[-5:,2].min())<op5
        assert blocks_q[-1]>=10**5*K
        assert math.isclose(a.ratio,blocks_q[-1]/m) and x.index[i]==a.time
        assert (blocks_q[-1]>=2*m if a.candidate else .75*m<=blocks_q[-1]<=1.5*m)
        assert (last==a.close*K or math.isclose(last,a.close*K))
        for n in [30,60]:
            net=(prices[i+1+n,0]*(1-.0004)/prices[i+1,0]-1-.0004)*100
            assert abs(net-getattr(a,'net'+str(n)))<1e-9
    for e in events.itertuples():
        verify_row(e)
    for e in events.filter(regex='^ref_').dropna().rename(columns=lambda c:c[4:]).itertuples():
        verify_row(e)


def main():
    events=load()
    controls=[]
    for m in MONTHS:
        btc=blocks(bars('um','BTC',m))
        for s in ALTS:
            x=bars('um',s,m)
            f=features(x,btc,None)
            e=events[(events.month==m)&(events.symbol==s)]
            audit(x,e)
            # Mutate all future OHLC and volumes at an actual event.
            t=e.time.iloc[len(e)//2]
            mutated=x.copy()
            mutated.loc[t:]*=2
            g=features(mutated,btc,None)
            pd.testing.assert_frame_equal(f.loc[:t],g.loc[:t])
            c=f[f.control].copy()
            i=c.minute.to_numpy()+1
            for k in (30,60):
                ratio=x.o.values[i+k]/x.o.values[i]
                c['net'+str(k)]=100*(ratio-1)-.04*(ratio+1)
            c['other']=s
            controls.append(c[['width','r5','r60','pos','other','net30','net60']])
    print('checked all event and control windows, 30 future mutations passed')
    # Control by other coins at same time. Sensitivity only, controls may be shared.
    universe=pd.concat(controls).rename_axis('time').reset_index()
    e=events.reset_index(names='id')
    h=e.merge(universe,on='time',suffixes=('','_other'))
    assert not (h.symbol==h.other).any()
    ok=(h.width-h.width_other).abs()<=.10
    ok&=(h.r5-h.r5_other).abs()<=.10
    ok&=(h.r60-h.r60_other).abs()<=.50
    for label,v in [('any',h),('close',h[ok])]:
        r=v.groupby('id')[['net30_other','net60_other']].median().join(e.set_index('id'))
        print(label,len(r),r.day.nunique())
        for n in ['30','60']:
            r['d']=r['net'+n]-r['net'+n+'_other']
            print(n,r['net'+n].mean(),r['d'].mean(),interval(r,['d']).round(5),
                  r.groupby('month').d.mean().round(5).to_dict())
    print('by side',e.groupby(['upflow','spot_side'])[['net30','net60']].agg(['mean','size']).round(5))
    print('quiet',e[e.quiet].cat60.value_counts().to_dict())
    print('max3',sum(e.max60>=3),sum(e.min60<=-3))


if __name__=='__main__':
    main()

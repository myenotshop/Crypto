from analyze import *
from stats import summarize

def recent():
    x=pd.read_csv('dec.csv')
    assert len(x)==45 and x.symbol.nunique()==37
    assert x.oi.count()==x.nok.count()==x.wok.count()==45 and x.sd.count()==38
    assert x.old60.count()==32 and x.gross30.count()==45 and x.gross60.count()==33
    assert x[['symbol','hh']].duplicated().sum()==0
    assert set(x[x.sd.isna()].symbol)==set('FIGHT LIT POWER RIVER USELESS VVV'.split())
    assert set((x.symbol+x.hh)[x.sv])=={'STRK20:40','VVV22:05','TRUMP23:15'}
    assert x.proxy.sum()==7 and (x.sv & x.proxy).sum()==2 and (x.proxy & x.held5).sum()==4
    print(x.loc[x.proxy|x.sv,'symbol hh r fd refmove typical sv proxy held5 oi sd nshare nok gross30 gross60'.split()].round(4).to_string(index=False))
    for flag in ['sv','proxy']:
        h=x[x[flag]]
        print(flag,h[['gross30','gross60']].agg(['count','mean','median']))
        print('confirmations',h.sd.gt(0).sum(),h.oi.gt(0).sum(),h.nok.sum(),h.dropna(subset=['sd']).shape[0])
    print('december', x.groupby('proxy')[['old30','old60']].mean())
    print('prior rounded diff > 0.005',[(k,(x['gross'+k]-x['old'+k]).abs().gt(.005).sum()) for k in ['30','60']])
    for i,r in x.iterrows():
        t=pd.Timestamp(r.time)
        y=bars(r.symbol,D,'um')
        z=bars(r.symbol,D,'spot')
        b=data(r.symbol,D,'bookDepth');o=data(r.symbol,D,'metrics')
        assert feature(y,z,t)==feature(y.loc[:t],z.loc[:t] if z is not None else None,t)
        assert attach(o,b,t)==attach(o[o.index<t],b[b.index<t],t)
    print('45 feature replays passed')

def history():
    x=pd.read_csv('historical.csv')
    h=x[x.strict]
    assert (len(x),len(h),x.symbol.nunique(),x.day.nunique())==(5163,866,15,59)
    for c in ['nage','npreage','wage','wpreage']:
        assert x[c].dropna().between(1,90).all()
    assert (x.proxy<=x.sell).all()
    # Validate feature cutoffs, prices, expense model and outcomes for each contract/month.
    for (s,m),g in x.groupby(['symbol','month']):
        y=bars(s,m,'um')
        for r in g.itertuples():
            t=pd.Timestamp(r.time)
            j=y.index.searchsorted(t)
            assert y.index[j]==t
            for n in (30,60):
                ratio=y.o.iloc[j+n+2]/y.o.iloc[j+2]
                assert abs(getattr(r,'net'+str(n))-(100*(ratio-1)-.04*(1+ratio)))<1e-7
        t=pd.Timestamp(g.iloc[0].time)
        z=bars(s,m,'spot')
        assert feature(y,z,t)==feature(y.loc[:t],z.loc[:t],t)
    print('5163x2 outcomes and 30 cutoffs passed')
if __name__=='__main__':
    recent()
    if 'dec' not in sys.argv:history()

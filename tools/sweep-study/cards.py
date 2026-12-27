from return_check import *
r=clean(load()[0])
cards=[]
for s,g in r.groupby('symbol'):
    m,_,_=read(s)
    o,h,l,c,v,q=[m[n].to_numpy() for n in ['open','high','low','close','quote_volume','taker_buy_quote_volume']]
    for x in g.itertuples():
        i=(x.stamp-START)//M
        level=(max(h[i-1440:i-60]) if x.side==1 else min(l[i-1440:i-60]))
        def bars(start,n,k):
            return [[float(o[t]),float(max(h[t:t+k])),float(min(l[t:t+k])),float(c[t+k-1])] for t in range(start,start+n*k,k)]
        a=(q if x.side==1 else v-q)[i:i+5]/np.median(v[i-1440:i])
        assert abs(a[:2].sum()-x.aq)<1e-6 and abs(a[3:].sum()-x.bq)<1e-6
        cards.append(dict(s=s,t=x.stamp,p=x.side,l=float(level),before=bars(i-25,30,1),flow=a.round(4).tolist(),
             a=round(x.aq,4),b=round(x.bq,4),g='steady' if pd.notna(x.z) else 'weak' if x.bq<1 else 'skip',
             after=bars(i+5,72,5),span=x.vol*level,y=x.outcome0,k=1+int((x.exit0-x.stamp)//M)-5))
cards.sort(key=lambda t:t['t'])
assert len(cards)==669
Path('cards.json').write_text(json.dumps(cards,allow_nan=False,separators=(',',':')))

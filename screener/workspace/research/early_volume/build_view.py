from pathlib import Path
from zipfile import ZipFile
from fetch import path,MONTHS,ALTS,verify
import pandas as pd
import json


def pack():
    x=pd.read_csv('events.csv')
    x=x.merge(pd.read_csv('prior.csv'),on=['symbol','time'],validate='1:1')
    x=x.sort_values(['time','symbol'])
    paths={}
    chart={}
    for (s,m),group in x.groupby(['symbol','month']):
        p=path('um',s,m)
        verify(p)
        raw=pd.read_csv(p)
        o=raw.open.to_numpy()
        five=raw.groupby(raw.index//5).agg({'open':'first','high':'max','low':'min','close':'last','quote_volume':'sum'}).to_numpy()
        def candles(i):
            rows=five[i//5-12:i//5].copy()
            lo,hi=rows[:,2].min(),rows[:,1].max()
            rows[:,:4]=(rows[:,:4]-lo)*100/(hi-lo)
            rows[:,4]*=100/rows[:,4].max()
            return rows.round(2).tolist()
        for a in group.itertuples():
            def curve(t):
                t=int(t)
                return [round((o[i]/o[t+1]-1)*100,3) for i in range(t+1,t+62,5)]
            chart[a.Index]=candles(a.minute)
            paths[a.Index]=[curve(a.minute),curve(a.ref_minute) if pd.notna(a.ref_minute) else None]
    out=[]
    for r in x.itertuples():
        out.append(dict(s=r.symbol,t=r.time[5:16],ref=str(r.ref_time)[5:16],ratio=round(r.ratio,2),
                     spot=round(r.spot,7),buy=round(r.buy_share*100,1),side=int(r.upflow),
                     pos=round(r.pos*100,1),prior=round(r.pre*100,1),width=round(r.width,3),
                     bars=chart[r.Index],vol=round(r.q),r5=round(r.r5,3),quiet=r.quiet,strict=r.strict,
                     net60=round(r.net60,5),n=round(r.net30,5),rn=round(r.ref_net30,5) if pd.notna(r.ref_net30) else None,a=r.cat30,b=r.cat60,
                     curve=paths[r.Index]))
    assert len(out)==5163
    return json.dumps(out,separators=(',',':'),allow_nan=False)


if __name__=='__main__':
    import sys
    f=Path('template.html')
    assert f.read_text('utf8').count('SERIES_JSON')==1
    Path(sys.argv[1]).write_text(f.read_text('utf8').replace('SERIES_JSON',pack()),encoding='utf8')

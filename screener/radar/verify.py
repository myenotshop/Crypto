"""Independent check from the saved raw candles, on the fixed six cuts only."""
from collections import Counter
from gather import coins,load
a=load('replay.json')
names=[s for s in coins(load('exchangeInfo.json')) if s!='BTCUSDT' and s not in a['missed']]
data={s:load('raw/'+s+'.json') for s in names}
cuts=a['trials']
result=Counter()
for j,trial in enumerate(cuts):
    i=119+j*60
    spent={};ranges={};hits={};n=trial['n']
    for s,bars in data.items():
        assert bars[i][0]+(480-i)*60000==a['cut']
        prev=[float(x[4]) for x in bars[i-61:i]]
        ranges[s]=max(prev)/min(prev)-1
        spent[s]=sum(float(x[7]) for x in bars[i-15:i])
        x=bars[i+1:i+61]
        assert len(x)==60
        price=float(x[0][1])
        h=max(float(k[2]) for k in x)/price-1
        l=1-min(float(k[3]) for k in x)/price
        hits[s]=max(h,l)>=.015
        if s in trial['symbols']:
            result['up']+=int(h>=.015); result['down']+=int(l>=.015)
            result['both']+=int(min(h,l)>=.015)
            result['any_close']+=int(any(abs(float(k[4])/price-1)>=.015 for k in x))
            result['final_close']+=int(abs(float(x[-1][4])/price-1)>=.015)
    for k,m in [('turnover',spent),('range',ranges)]:
        group=sorted(names,key=lambda s:(-m[s],s))[:n]
        assert trial[k]==sum(hits[s] for s in group)
    assert trial['selected']==sum(hits[s] for s in trial['symbols'])
    assert trial['hits']==sum(hits.values())
    result.update(trial['why'])
print(result)
print('unique',len({s for x in cuts for s in x['symbols']}))

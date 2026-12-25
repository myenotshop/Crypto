from depth import load,match
from alive import alive
from collections import Counter
import json
a=load('replay.json')
t=a['cut']-95*60000
results=[]
for item in match(a):
    symbol=item['symbol']
    bars=load('prior/'+symbol+'.json')
    assert len(bars)==1440 and all(x[0]==t-(1440-i)*60000 and x[6]==x[0]+59999 for i,x in enumerate(bars))
    x=alive([float(v[4]) for v in bars],.1+item['spread'])
    raw=[y for group in load('samples.json') for y in group if y and y['symbol']==symbol]
    result=dict(symbol=symbol,active=x['hours'],direction=item['regime'],span=round(item['band'],3),
                spread=round(item['spread'],4),prior=x['ok'],observations=len(set(z['at'] for z in raw)))
    if result['observations']==3:
        result.update(maxSpread=max(z['spread'] for z in raw),minDepth=min(min(z['bid100'],z['ask100']) for z in raw),
                      first=min(z['at'] for z in raw),last=max(z['at'] for z in raw))
    result['eligible']=x['ok'] and result.get('maxSpread',100)<=.05 and result.get('minDepth',0)>=5000
    results.append(result)
print(json.dumps(results,ensure_ascii=False,indent=1))
with open('assessment.json','w') as out:json.dump(results,out)

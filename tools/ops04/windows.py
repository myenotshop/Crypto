"""Counterfactual capacity, not elapsed time saved. Adjacent matched ordinary cycles."""
import json
from pathlib import Path
from statistics import median
from timeline import duration, require


def opportunities(rows, ends):
    duration(rows)
    finish = {x['id']:x['completed'] for x in ends}
    require(len(finish)==len(ends),'duplicate end')
    require(set(finish)=={r['id'] for r in rows if 'started' in r},'unknown or incomplete history')
    for row in rows:
        if row['id'] in finish:
            require(finish[row['id']]>=row['started'],'backdated end')
    caps=[]
    for prior,current in zip(rows,rows[1:]):
        if prior['id'] not in finish or current['id'] not in finish:
            continue
        if any(r['next']-r['start']>=800 for r in (prior,current)):
            continue
        free=max(0,1000*current['ack']-max(finish[prior['id']],1000*current['start']))
        prep=1000*max(0,current['next_first'][0]-current['final'][0])
        caps.append((free,prep,current['next']-current['start']))
    return dict(adjacent=len(caps),seconds=sum(c for _,_,c in caps),
                median_free_ms=median(f for f,_,_ in caps) if caps else None,
                fits=sum(f>=p>0 for f,p,_ in caps),
                ceiling_ms=sum(min(f,p) for f,p,c in caps),
                if_30s_ms=sum(min(f,p,30000) for f,p,c in caps))


if __name__=='__main__':
    def data(file):
        return json.loads(Path(__file__).with_name(file).read_text())
    print(json.dumps(opportunities(data('events.json'),data('ends.json'))))

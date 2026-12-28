"""Offline OPS04 timing. Input: ordered, verified metadata. No PR writes or launches."""
import json
from pathlib import Path
import re
from statistics import median
import sys


def require(test, message):
    if not test:
        raise ValueError(message)


def duration(rows):
    result, previous = [], None
    prs, names = set(), set()
    for r in rows:
        name = r['id']
        a, b, c = (r[k] for k in ('start','ack','next'))
        p, q, u = (r[k] for k in ('ask_pr','ack_pr','next_pr'))
        for key in ('first','final','next_first'):
            when, sha = r[key]
            require(type(when) is int and re.fullmatch('[0-9a-f]{40}',sha),key)
        require(name not in names and r['next_id'] not in names|{name}, 'duplicate ID')
        require(not {p,q,u} & prs and 0 < p < q < u,'PR identity')
        require(all(type(v) is int for v in (a,b,c,p,q,u,r['n'])) and r['n']>0,'units')
        names.add(name)
        prs.update((p,q))
        if previous:
            require((name,p,a,r['first']) == tuple(previous[k] for k in
                    ('next_id','next_pr','next','next_first')),'broken chain')
        previous = r
        first, final, following = (r[k][0] for k in ('first','final','next_first'))
        require(first<=a<=b<=final<=c and following<=c,'clock')
        matched = None
        if 'started' in r or 'scheduled' in r:
            require(b*1000<=r['scheduled']<=r['started']<=final*1000,'run clock')
            matched = r['started']-b*1000
        # If preparation moves earlier, never count two simultaneous phases twice.
        result.append(dict(id=name, n=r['n'], reply=b-a, review=final-b,
                           prepare=max(following-final,0), publish=c-max(following,final),
                           already_prepared=int(following<final), wait_ms=matched,
                           post=c-b, cycle=c-a))
    require(result,'no observations')
    return result


def stats(data):
    fields = ('n','reply','review','prepare','publish','post','cycle','already_prepared')
    s = {k:sum(x[k] for x in data) for k in fields}
    require(s['review']+s['prepare']+s['publish']==s['post']==s['cycle']-s['reply'],'balance')
    matched = [x['wait_ms'] for x in data if x['wait_ms'] is not None]
    return dict(s, cycles=len(data),median_s={k:median(x[k] for x in data)
        for k in ('reply','review','prepare','publish','post')},
        launch_sample=len(matched),launch_sum_ms=sum(matched),
        launch_median_ms=median(matched) if matched else None,
        sampled_post=sum(x['post'] for x in data if x['wait_ms'] is not None))


def summary(rows):
    data = duration(rows)
    return {'all':stats(data),'sensitivity_only_under_800s':stats([x for x in data if x['cycle']<800])
            if any(x['cycle']<800 for x in data) else None,
            'long_cycles':[x for x in data if x['cycle']>=800]}


if __name__=='__main__':
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('events.json')
    print(json.dumps(summary(json.loads(path.read_text(encoding='utf-8'))),indent=2))

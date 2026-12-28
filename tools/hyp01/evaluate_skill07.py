import json
from statistics import mean
from bench07 import path
from brain06 import CONTINUE, STOP, PASS
from skill07 import MatchedScore


def run(seed, name):
    state = MatchedScore()
    for t,y in enumerate(path(seed,name),1):
        r = state.forecast()
        if t>80:
            truth = CONTINUE if y else STOP
            yield dict(old=r['prior_answer'],new=r['answer'],actual=truth,status=r['skill'],
                       old_loss=(r['corrected_p']-y)**2,new_loss=(r['evaluation_p']-y)**2)
        state.resolve(t,y,r)


def report(name):
    runs=[list(run(seed,name)) for seed in range(9100,9228)]
    rows=sum(runs,[])
    shared=[r for r in rows if r['new']!=PASS]
    assert all(r['old']==r['new'] for r in shared)
    old=[r for r in rows if r['old']!=PASS]
    def count(xs):
        return [len(xs),sum(r['old']!=r['actual'] for r in xs)]
    return dict(old=count(old),new=count(shared),withheld=len(old)-len(shared),
                worse_paths=sum(any(r['status']=='worse' for r in row) for row in runs),
                worse=sum(r['status']=='worse' for r in rows),
                brier=[round(mean(r[key] for r in rows),6) for key in ('old_loss','new_loss')])


if __name__=='__main__':
    print(json.dumps({s:report(s) for s in ('stable','flip','loss','softer','noise','gradual')},
                     sort_keys=True,indent=2))

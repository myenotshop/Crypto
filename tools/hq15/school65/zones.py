"""Always report linked observations, even if assigning a phase is not justified."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'school64'))
from complete import apply
def answer(data):
    nodes,edges=data
    old=apply(data)
    actions={i for i,t in enumerate(nodes) if t in 'BR'}
    if len(actions)!=1:raise ValueError('one action required')
    action,=actions
    origins={action}|{i for i,t in enumerate(nodes) if t in 'WL' and f'{i}:{action}' in edges}
    observations={}
    for a,kind,b in edges:
        if kind=='>' and int(a) in origins and nodes[int(b)] in 'UVM':
            observations.setdefault(int(b),[]).append(a+kind+b)
    seen=[dict(node=i,move=nodes[i],via=sorted(v)) for i,v in sorted(observations.items())]
    return dict(phase=old.get('definition',0),why=old['reason'],
                author=old.get('course_effect'),observations=seen,
                comparison=old.get('observed_effect','no_supported_definition'),
                phase_basis=old['references'])
if __name__=='__main__':
    for line in sys.stdin:print(json.dumps(answer(json.loads(line)),ensure_ascii=False))

from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from complete import apply
from concept import infer
course=json.loads(Path('../school61/course.json').read_bytes())[0]['terms']
for graph in json.loads(Path('c.json').read_bytes()):
    y=apply(graph)
    assert y['term']==infer(graph)['term'] and y['reason']==infer(graph)['reason']
cases=0
for n,area,expected,opposite in [(4,'WGBH','U','V'),(5,'WGRP','V','U')]:
    edges=['0:2','1:2','2/3']
    for tail,state in [('', 'not_provided'),('M','direction_unknown'),(expected,'consistent'),(opposite,'conflict')]:
        y=apply([area+tail,edges+(['2>4'] if tail else [])])
        assert y['term']==(0 if state=='conflict' else n) and y['observed_effect']==state
        assert course[n-1]['meaning'].endswith(y['course_effect'])
        cases+=1
    for inp,why in [(['L'+area[1:],edges],'wide_zone'),([area,edges[:1]+edges[2:]],'actor_unknown'),
                    ([area,edges[:2]],'purpose_unknown'),([area+opposite,edges],'not_provided')]:
        y=apply(inp)
        assert y.get('observed_effect',y['reason'])==why
        cases+=1
extra=[
('WGBT',['0:2','1:2','2/3'],'purpose_contradiction'),
('WGBP',['0:2','1:2','2/3'],'required_purpose_unsupported'),
('AUDA',['0>1','1>2','3>1'],'competing_paths'),
('AUD',['0>1','1>2','2>1'],'contradictory_time')]
chain=['0:1','3:4','6:1','6:4','1+2','4+5','2>3']
for delta,why in [(chain[:-1],'unlinked_phases'),(chain[:4]+chain[5:],'missing_cause'),
                  (chain+['1!2'],'conflicting_evidence'),(chain+['4+2'],'conflicting_direction')]:
    extra.append(('ABUDRVG',delta,why))
for nodes,links,why in extra:
    y=apply([nodes,links])
    assert y['term']==0 and y['reason']==why,y
    cases+=1
print('12 earlier cases +',cases,'open checks, including both course consequences')

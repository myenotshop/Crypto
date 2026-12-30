"""Ground a learned decision in exact spans. Keys are never inputs."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_item import observe
rules={int(k):set(v) for k,v in json.loads(Path(__file__).with_name('memory.json').read_bytes()).items()}
def answer(text):
    s,f,e=observe(text)
    cited={}
    def add(*keys):
        for k in keys:
            if k in e:
                a,b,t=e[k]
                if not (0<=a<b<=len(s) and s[a:b]==t):raise ValueError(k)
                cited[k]=[a,b,t]
    add('phase1','phase2','start','end','inside','series','movement','rise','fall','denied_move')
    if 'series' in f:
        add('actor','absent','unknown_actor','action_missing','build','release','cause','uncertain')
    def result(n,why):
        return dict(object=s,term=n,basis=why,quotes=cited)
    if 'inside' in f:return result(0,'inside')
    if 'same' in f:return result(0,'same_phase_type')
    choices=[k for k,req in rules.items() if req<=f]
    if len(choices)>1:return result(0,'ambiguous')
    if 'series' in f:
        if 'absent' in f:return result(0,'actor_excluded')
        if choices==[6]:return result(6,'chain_action_causes_move')
        for fact in ['actor','action','move','cause']:
            if fact not in f:return result(0,'missing_'+fact)
        return result(0,'unparsed')
    if choices==[1]:return result(1,'movement_between_phases')
    if 'move' not in f:return result(0,'missing_move')
    add('build','release')
    if 'start' in e:return result(0,'missing_end')
    if 'end' in e:return result(0,'missing_start')
    if 'build' in e or 'release' in e:return result(0,'missing_pair')
    return result(0,'unparsed')
if __name__=='__main__':
    for line in sys.stdin:
        print(json.dumps(answer(line.strip()),ensure_ascii=False))

"""Guarded practice entry point. Input per line: {"rows": [...], "t": n}."""
import sys,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from chain import series
from source_check import Memory,refresh,load_inputs
from lesson import PINS,SRT
from gaps import sha
def guarded(m,course,rows,t):
    def verify():
        rev,v=refresh(m,load_inputs(course))
        history,_=m.history('L1','context-53')
        if not history or v.get('policy_recheck') or v['changed']:return None
        proof=history[-1]
        if (proof['sources']!=PINS or proof['policy']!=v['policy'] or proof['parent_revision']!=rev
            or proof['proof']!=json.loads((here/'verified.json').read_bytes())):return None
        for (scope,) in m.db.execute("SELECT DISTINCT scope FROM revisions WHERE lesson='L1' AND scope LIKE 'window-%'"):
            for k,info in m.pending('L1',scope).items():
                if info['state']=='recheck' or any(s['kind'] not in ('question','similar_word')
                    for s in info.get('signals',[])):return None
        return rev
    before=verify()
    result=series(rows,t) if before else None
    if not result or verify()!=before:return dict(state='recheck',trade=False,credit=False)
    return dict(state='review' if result.get('requires_review') else 'practice_only',
            exercise=result,author_rule=None,trade=False,credit=False)
if __name__=='__main__':
    with Memory(sys.argv[2]) as m:
        for line in sys.stdin:
            print(json.dumps(guarded(m,sys.argv[1],**json.loads(line))))

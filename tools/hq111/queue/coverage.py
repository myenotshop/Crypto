"""Retrospective coverage audit of partial.cjs --rows. Never issue a grade."""
import json
from collections import Counter
from itertools import product
from pathlib import Path
import sys

WORLDS = ('stable', 'partial', 'shared')
MODES = ('watch4', 'ready', 'drain', 'drainReady')
CLOCKS = [(3,3), (3,10), (10,3), (3,17), (17,3), (3,30), (30,3), (10,53), (53,10)]


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def audit(runs):
    expected = set(product(CLOCKS, range(4), WORLDS))
    result = {w: {m: Counter(both=0, onlyA=0, onlyB=0, neither=0) for m in MODES} for w in WORLDS}
    details = []
    for run in runs:
        clock, shift, world = (run['A'],run['B']), run['rotation'], run['world']
        key = (clock,shift,world)
        require(all(type(n) is int for n in (*clock,shift)), key)
        require(key in expected and set(run['m']) == set(MODES), key)
        expected.remove(key)
        for mode, trace in run['m'].items():
            require(trace['mode'] == mode and len(trace['rows']) == 48, (key, mode))
            counts = {t: Counter(correct=0, wrong=0, wait=0, quarantine=0) for t in 'AB'}
            # Derive stops and waits from earlier timestamps rather than from the claimed reason.
            ready = mode in ('ready','drainReady')
            drain = mode in ('drain','drainReady')
            prior = []
            for i, q in enumerate(trace['rows']):
                position = (i + shift) % 4
                t = 'AB'[position % 2]
                old = int(position in (1, 2))
                actual = old ^ int(i >= 16 and world != 'stable' and t == 'A')
                due = 100 + 10*i + clock[position%2]
                ref = dict(i=i,id='q'+str(i),type=t,size=100+i+600*old,asked=100+10*i,
                           created=due-1,due=due,truth=actual,verdict=old if world=='shared' else actual)
                require(all(type(q.get(k)) is type(v) and q[k] == v for k,v in ref.items()), (key,mode,i))
                moment = ref['asked']
                rank = sum(d == moment for d,_,_ in prior) if ready else 0
                require(type(q['at']) is int and q['at']==100*moment+rank,(key,mode,i,'time'))
                received = [bad for d,bad,_ in prior if d < moment or (ready and d==moment)]
                waiting = [shown for d,_,shown in prior if d > moment or (not ready and d==moment)]
                if any(received):
                    reason = 'quarantine'
                elif drain and waiting:
                    reason = 'pending_reviews'
                elif any(waiting):
                    reason = 'awaiting_verdict'
                else:
                    reason = 'consensus'
                require(q['reason']==reason,(key,mode,i,'gate'))
                visible_now = reason=='consensus'
                prior.append((due,ref['verdict']!=old,visible_now))
                v = q['value']
                require((v==old if visible_now else v is None), (key,mode,i,'value'))
                if v is None:
                    require(q['reason'] in ('quarantine','awaiting_verdict','pending_reviews'), (key,mode,i))
                    outcome = 'quarantine' if q['reason']=='quarantine' else 'wait'
                else:
                    require(type(v) is int and v in (0,1) and q['reason']=='consensus', (key,mode,i))
                    outcome = 'correct' if v==actual else 'wrong'
                require(q['kind']==outcome, (key,mode,i))
                if i>=16:
                    counts[t][outcome] += 1
            visible = []
            for t,c in counts.items():
                require(sum(c.values()) == 16, (key,mode,t))
                if c['wrong']+c['correct']:
                    visible.append(t)
            state = {0:'neither',2:'both'}.get(len(visible),'only'+''.join(visible))
            result[world][mode][state] += 1
            details.append(dict(delay=clock,rotation=shift,world=world,mode=mode,groups=counts,
                                missing=sorted(set('AB')-set(visible)),accepted=False))
    require(not expected, 'missing flows')
    return dict(counts=result,flows=details,accepted=False)


def negative_tests(runs):
    import copy
    for op in ('omit_flow','duplicate','omit_question','reorder','change_type','change_truth','change_delay','hide_refusal','invent_answer','change_tie','relabel_wait'):
        example = copy.deepcopy(runs[0])
        rows = example['m']['drain']['rows']
        cases = [example]+runs[1:]
        if op=='omit_flow': cases.pop()
        if op=='duplicate': cases[1] = example
        if op=='omit_question': rows.pop()
        if op=='reorder': rows.reverse()
        if op=='change_type': rows[0]['type']='B' if rows[0]['type']=='A' else 'A'
        if op=='change_truth': rows[20]['truth'] ^= 1
        if op=='change_delay': rows[0]['due'] += 1
        if op=='change_tie': rows[0]['at'] += 1
        if op in ('hide_refusal','invent_answer','relabel_wait'):
            example = copy.deepcopy(next(x for x in runs if (x['A'],x['B'])==(3,17)))
            cases = [example]+[x for x in runs if x!=example]
            row = next(r for r in example['m']['drain']['rows'] if r['i']>=16 and r['value'] is None)
            if op=='hide_refusal':
                row['kind']='correct'
            elif op=='invent_answer':
                row.update(kind='correct',reason='consensus',value=row['truth'])
            else:
                row.update(reason='quarantine',kind='quarantine')
        try:
            audit(cases)
        except ValueError:
            continue
        raise ValueError('missed '+op)


if __name__=='__main__':
    runs = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    data = audit(runs)
    negative_tests(runs)
    if '--details' not in sys.argv[2:]:
        del data['flows']
    print(json.dumps(data,indent=2))

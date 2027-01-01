"""Isolated post-exam adapter. No ID, scoring key, future bars or quote requests.
Requires independent80.py and replay_a9.py from archived G80 in PYTHONPATH.
"""
from replay_a9 import Revised, pivot, edge
from json import dumps

class Choice(Exception): pass
def calculate(rows,t,choices):
    class Path(Revised):
        def __init__(self,seq):
            self.journal=[]
            super().__init__(seq)
        def movement(self):
            # E82's chart format names two ranges outside the scored types.
            result=super().movement()
            if result!={'ждать':'відкат'} or not self.leg:return result
            a,b,c=self.leg
            span=abs(b[1]-a[1])
            if span==0:return result
            pct=100*abs(b[1]-c[1])
            if not (30*span<pct<45*span or pct>75*span):return result
            return {'тип':'без назви' if pct<45*span else 'глибше 75',
                    'опори':dict(zip(('початок','кінець','відкат'),map(self.pair,self.leg)))}
        def record(self,kind,level,p,role):
            super().record(kind,level,p,role)
            if p:self.journal.append(self.points[-1][:])
        def take(self,i,row):
            self.prior=self.d,self.base,self.top
            super().take(i,row)
        @property
        def use_unconfirmed(self):
            d,b,old=self.prior
            i=self.i
            if pivot(self.rows,b[0],i,d) is not None:return False
            j=edge(self.rows,old[0],i,d)
            event=(self.rows[1][0]-self.rows[0][0],self.rows[i][0],old,self.point(j,d))
            if event not in choices:raise Choice(event)
            return choices[event]
    p=Path(rows)
    a=p.answer(t)
    if t['вопрос']=='график' and 'точки' in a:
        a=dict(a)
        a['точки']=[v for v in p.journal if v[3]>=t['начало']]
    return a

def verdict(rows,task,student,limit=64):
    """One verdict per requested field. Conservative refusal on excessive forks."""
    if len(rows)<2 or any(b[0]-a[0]!=900 for a,b in zip(rows,rows[1:])):
        return {'ждать':'неполные M15'}
    question={k:task[k] for k in ('вопрос','вид','начало') if k in task}
    pending=[{}]
    compare=lambda x:dumps(x,sort_keys=True,ensure_ascii=False)
    first=None
    for _ in range(limit):
        if not pending: break
        seen=pending.pop()
        try: ans=calculate(rows,question,seen)
        except Choice as e:
            pending.extend({**seen,e.args[0]:v} for v in (True,False))
            continue
        value=compare(ans)
        if first is None:first=value
        if first!=value:return {'ждать':'Б3'}
    if pending:return {'ждать':'лимит развилок'}
    if compare(student)!=first:return {'ждать':'расхождение расчётов'}
    return student

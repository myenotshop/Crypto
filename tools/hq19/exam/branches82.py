"""Only B3 candidates from the replay. Each disputed event branches separately."""
from pathlib import Path
import sys
base,root,folder,calc=map(Path,sys.argv[1:])
sys.path.insert(0,str(base))
from verify80 import read,require,graded
from replay_a9 import Revised, pivot, edge

class NeedChoice(Exception):
    pass

def walk(rows,t,choices):
    class Variant(Revised):
        def __init__(self,seq):
            self.journal=[]
            super().__init__(seq)
        def take(self,i,row):
            self.prior=self.d,self.base,self.top
            super().take(i,row)
        def record(self,kind,level,p,role):
            super().record(kind,level,p,role)
            if p:self.journal.append(self.points[-1][:])
        @property
        def use_unconfirmed(self):
            d,b,old=self.prior
            i=self.i
            if pivot(self.rows,b[0],i,d) is not None:
                return False  # V5: same bar, break takes priority
            j=edge(self.rows,old[0],i,d)
            event=(self.rows[1][0]-self.rows[0][0],self.rows[i][0],old,self.point(j,d))
            if event not in choices:
                raise NeedChoice(event)
            return choices[event]
    v=Variant(rows)
    ans=v.answer(t)
    if t['вопрос']=='график':
        ans['точки']=[p for p in v.journal if p[3]>=t['начало']]
    return ans

def enumerate_answers(rows,t,choices):
    try:
        yield choices,walk(rows,t,choices)
    except NeedChoice as missing:
        for pick in (False,True):
            yield from enumerate_answers(rows,t,{**choices,missing.args[0]:pick})

if __name__=='__main__':
    from prices import candles,load
    e=root/'practice82/e'
    tasks=read(sorted(e.glob('*/second.jsonl')))
    key=read(sorted(e.glob('*/expected.jsonl')))
    before=read([calc],'7f7a9bd20a04de98aa3ca5fa9ae84814b115c19c21ce8f6fab58ec85434b7804')
    changed=[]
    for i,info in before.items():
        if not info['early']:continue
        t=tasks[i]
        rows=candles(folder,t)
        for choices,got in enumerate_answers(rows,t,{}):
            same=graded(t['вопрос'],key[i]['ответ'],got)
            if not same:changed.append(i)
            print(i,t['файл'],t['вопрос'],choices,'same' if same else got)
        load.cache_clear()
    require(changed==['Э78-273'],'sensitivity')

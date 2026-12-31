"""Local sizing experiment. Use archived final notes plus synthetic padding. No input to the reader."""
import runpy,sys,json,io,contextlib
from pathlib import Path
if not __debug__:raise RuntimeError()
with contextlib.redirect_stdout(io.StringIO()):
    g=runpy.run_path(str(Path(__file__).with_name('one_gap.py')))
r=g['r']
reader=g['reader']
for s,num,threshold in [('B',151,1862),('A',191,7327),('B',196,6095),('B',317,7892)]:
    notes=[{k:p[r['sides'][s]][k] for k in ('first','last','observations','rules','gaps')} for p in r['parts']]
    i=num-1
    k=r['e']['address'](r['ref'],s,num)[-1]
    raw=json.loads(r['ref'][k])['reply']
    def groups(rows):
        groups=list(reader['group_notes'](rows))
        return [(b[0]['first'],b[-1]['last'],len(b),reader['flatten'](b)) for b in groups]
    initial=groups(notes)
    for delta in (1,threshold-1,threshold):
        remaining=delta
        v=notes[i].copy()
        original=raw.copy()
        for f in ('gaps','rules','observations'):
            add=min(4200-len(original[f]),remaining)
            assert v[f].startswith(raw[f])
            original[f]+='я'*add
            v[f]=original[f]+v[f][len(raw[f]):]
            remaining-=add
        assert not remaining and reader['validate'](original,v['first'],v['last'])
        assert all(len(original[f])<=4200 for f in ('gaps','rules','observations'))
        assert len(reader['flatten'](v))-len(reader['flatten'](notes[i]))==delta
        new=groups(notes[:i]+[v]+notes[i+1:])
        changed=[j for j,b in enumerate(new) if b[2]>1 and (j>=len(initial) or initial[j]!=b)]
        carried=[j for j,b in enumerate(new) if b[2]==1]
        print(s,num,'extra',delta,'changed batches',len(changed),'range',changed[0],changed[-1],'sizes',new[i//10][2],new[-1][2],'singletons',carried)
        assert changed[0]==i//10 and (len(changed)==1)==(delta<threshold)
        assert all(len(row[-1])<=52011 for row in new)

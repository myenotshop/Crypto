"""Два исходных дефекта на выбранном коде. python repro.py base, затем python repro.py build."""
import sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import engine,sequence
c=[dict(number=1,start_ms=1130,end_ms=1320,text='x',stamp='')]
times=(0,.04,.08,1.60,1.64,1.68)
engine.choose([(t,0.) for t in times],c)
print('choose · слова 1.130–1.320 · кадр',times[c[0]['frame']],'с ·','ПОКАЗАН ПОЗЖЕ СЛОВ' if times[c[0]['frame']]>1.32 else 'был на экране')
ts=[i/10 for i in range(25)]
m=dict(mode='native',count=25,picks=[dict(i=i,t=t,change=0.) for i,t in enumerate(ts)],cues=[dict(number=1,start_ms=750,end_ms=2150,text='фраза',stamp='x')])
with tempfile.TemporaryDirectory() as d:
    for b in sequence.plan(Path(d),m):
        main=[x['number'] for x in b['lines']+b.get('sounding',[])]
        print('plan · кадры',b['first'],'–',b['last'],'· основные реплики',main,'· контекст',[x[0] for x in b['context']])

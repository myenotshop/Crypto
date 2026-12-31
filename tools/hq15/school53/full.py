"""Entire local regression set. These are engineering checks, never an exam."""
from pathlib import Path
import subprocess,sys,json,hashlib
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from chain import series
from test53 import packets,B,inverse

def run(*args):
    return subprocess.check_output([sys.executable,'-I','-B',*args],cwd=root)

def accuracy(log):
    target={'P':([['CONF',13],['CONF',20]],16,14402),
            'Q':([['CONF',15],['BOS',20]],10,5398),
            'R':([['CONF',15]],10,856)}
    return {k:(v[-1]['events'],v[-1]['point'],v[-1]['bos_line'])==target[k] for k,v in log.items()}

def check():
    run('test53.py')
    run('../gaps52/test52.py',str(Path(sys.argv[1]).resolve()))
    for script,filename in [('train','memory'),('first','first'),('next','answers'),('pure','out'),('replay','replay')]:
        assert run(script+'.py')==(root/(filename+'.json')).read_bytes()
    print(run('compare.py').decode().strip(),run('check_next.py').decode().strip())
    first=json.loads((root/'out.json').read_bytes())
    again=json.loads((root/'replay.json').read_bytes())
    assert accuracy(first)==dict(P=False,Q=True,R=True)
    assert all(accuracy(again).values())
    print('unmarked first',accuracy(first),'replay',accuracy(again))
    for k,v in again.items():
        assert v[-1]['requires_review'] and not v[-1]['credit']
        assert v[-1]['first_pullback']['counterbars']==2
        assert all(not x['trade'] for x in v)
        for j,row in enumerate(v,1):
            assert row.get('events',[])==[item for item in v[-1]['events'] if item[1]<=j]
    assert again['P'][18]['bos_line']==14673 and again['P'][19]['bos_line']==14402
    assert again['P'][19]['transfers'][0]['counter_reading']=='not_established'
    # Contrast with three clear counter-candles, then a second clean extension.
    tail=[[124,129,122,128],[128,128,123,125],[125,126,120,122],[122,124,118,120],
          [120,126,119,125],[125,132,124,130],[130,136,129,134],[134,140,131,138]]
    for bars in [B+tail,inverse(B+tail)]:
        a=series(packets(bars),len(bars))
        assert a['events']==[['CONF',14],['CONF',22]],a
        assert not a['requires_review'] and a['first_pullback']['counterbars']==3
        assert a['point']==18 and a['known']==22
        assert series(packets(bars),21)['known']==14
    print('three counter-candles in two directions verified')
if __name__=='__main__':check()

"""Only the harness reads the visible example from Claude. Scores are not a closed exam."""
from pathlib import Path
from hashlib import sha256
import json,sys,subprocess
P=Path(__file__).resolve().parent
raw=(P/'key.json').read_bytes()
assert sha256(raw).hexdigest()=='471971b6abcd4cbf9a4421256e6e4649bd7158f5302a7ed20199cf25a8ac5534'
key=json.loads(raw)
def packets(bars):
    return [dict(stream='SIM/M1',received=i,end=i,final=True,**dict(zip('ohlc',bar))) for i,bar in enumerate(bars,1)]
def ask(items):
    data=''.join(json.dumps(dict(t=t,rows=rows))+'\n' for t,rows in items)
    p=subprocess.run([sys.executable,'-I','-B',str(P/'practice49.py')],input=data,text=True,capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr)
    return list(map(json.loads,p.stdout.splitlines()))
def mirror(bar):
    o,h,l,c=bar
    return [300-o,300-l,300-h,300-c]
def run():
    results={};n=0
    for label,fn in [('original',lambda a:a),('mirror',mirror)]:
        branches=[]
        for suffix in ('yes','no'):
            bars=list(map(fn,key['common']+[key[suffix]]))
            stream=packets(bars)
            data=[(i,stream[:i]) for i in range(1,len(stream)+1)]
            responses=ask(data)
            assert len(responses)==14 and all(x['state']=='waiting' for x in responses[:10])
            scalar=lambda n:n if label=='original' else 300-n
            for i,x in enumerate(responses[10:],11):
                assert (x['point'],x['price'],x['local_at'])==(key['low_bar'],scalar(key['low']),key['local_at'])
                assert x['line_candidate']==scalar(key['level']) and x['line_known_at']==11
                if i<14:assert x['state']=='local' and x['role'] is None
            last=responses[-1]
            if suffix=='yes':
                assert last['role']==('HL' if label=='original' else 'LH') and last['confirmed_at']==key['confirm_at']
            else:assert last['state']=='unresolved' and last['role'] is None
            branches.append(responses)
            results[label+'_'+suffix]=last
            n+=len(responses)
        assert branches[0][:-1]==branches[1][:-1]
    stream=packets(key['common']+[key['yes']])
    changed=[dict(b) for b in stream]
    changed[10]['received']=14
    corrupt=ask([(14,stream[:-1]),(14,stream+[stream[-1]]),(14,changed),(13,stream),(14,list(reversed(stream)))])
    assert [r['state'] for r in corrupt]==['invalid','invalid','unresolved','local','candidate']
    assert corrupt[-1]==results['original_yes']
    return dict(open_exercise=True,closed_exam=False,states=n,controls=len(corrupt),results=results)
if __name__=='__main__':print(json.dumps(run(),indent=2))

import hashlib,json,sys,copy
from pathlib import Path
root=Path(__file__).resolve().parent

def read(name):return json.loads((root/name).read_bytes())
def check(key,answers,charts):
    assert set(key)==set(charts)==set(answers)
    result={}
    for tag,ref in key.items():
        track=answers[tag]
        ok=len(track)==len(charts[tag])
        for i,x in enumerate(track,1):
            expected=[item for item in ref['events'] if item[1]<=i]
            ok &= ((x.get('events') or [])==expected and x['trade'] is False)
            if expected:
                ok &= x['trend']==ref['trend'] and x['requires_review'] is False
        ok &= (track[-1]['bos_line'],track[-1]['point'])==(ref['line'],ref['point'])
        result[tag]=ok
    return result

if __name__=='__main__':
    assert hashlib.sha256((root/'key.json').read_bytes()).hexdigest()==(root/'key.sha256').read_text().split()[0]
    key,a,c=map(read,['key.json','first.json','charts.json'])
    print(check(key,a,c))
    assert all(check(key,a,c).values())
    for k in a:
        bad=copy.deepcopy(a)
        for step in bad[k]:step['events']=[]
        assert not check(key,bad,c)[k]
        bad=copy.deepcopy(a)
        bad[k][-1]['events'].pop()
        assert not check(key,bad,c)[k]
        bad=copy.deepcopy(a)
        bad[k][key[k]['events'][0][1]-2]['events']=[key[k]['events'][0]]
        assert not check(key,bad,c)[k]
    print('9 controls rejected')

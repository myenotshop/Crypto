import json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from practice import run
from check_zones import seals,read
from terms import classify,memory
from learn import train,examples
def verify():
    seals('exam')
    data=read('exam')
    l=read('exam-l')
    s=read('exam-s')
    actual=Path('exam-first.jsonl')
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'repeat'
        run(data,p)
        assert p.read_bytes()==actual.read_bytes()
    a=[json.loads(line) for line in actual.read_text().splitlines()]
    assert len(a)==len(l)==len(data)==28
    effects={None:None,'U':'Виникає висхідний тренд.','V':'Виникає низхідний тренд.'}
    for i,(row,k,y) in enumerate(zip(data,l,a)):
        if i<4:
            n,reason,effect,move=k
            assert [n,effect,move]==s['phases'][i]
            assert [y['phase'],y['why'],y['author']]==[n,reason,effects[effect]]
            assert [x['move'] for x in y['observations']]==([move] if move else [])
            for obs in y['observations']:
                assert row[0][obs['node']]==obs['move'] and set(obs['via'])<=set(row[1])
            assert y['comparison']==['no_supported_definition','conflict','no_supported_definition','not_provided'][i]
        else:
            assert y['term']==s['terms'][i-4] and [y['term'],y['reason']]==k
            facts=y['facts']
            if row[0]=='leg':
                assert facts['context']==row[1] and facts['start']==row[2] and facts['end']==row[3]
                assert facts['change']==(1 if row[3]>row[2] else -1 if row[3]<row[2] else 0)
            elif row[0]=='pair':assert facts['first']+facts['second']==row[1:]
            else:assert list(facts.values())==row[1:]
    assert memory==train(examples)
    print('28 first outputs verified. Row 24 already seen. Rows 5,8,10 are related.')
    for context in 'UV?':
        for start,end in [('1.000000000000001','1.000000000000002'),('12','5'),('14','14.0')]:
            def f(d):return classify(['leg',context,start,end,d])
            assert f(1)==f(10000)
    for side in 'HL':
        assert classify(['pair',side,'1.000000000000001',1,side,'1.000000000000002',1])['term']==(10 if side=='H' else 11)
        assert classify(['pair',side,3,5,'L' if side=='H' else 'H',2,5])['reason']=='different_roles'
    assert classify(['structure','N','Y','Y','Y','Y'])['reason']=='conflicting_status'
    assert classify(['structure','N','N','N','Y','N'])['reason']=='manipulation_excluded'
if __name__=='__main__':verify()

from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frames import predict,extract,reason
from checks import verify
def controlled():
    # Diagnostic tests on stated facts, never included in accuracy on natural language.
    leg={'linked':True,'movement':True}
    up=dict(leg,start='A',end='D',rise=True)
    down=dict(leg,start='D',end='A',fall=True)
    narrow=dict(narrow=True,actor=True,build=True,resell=True)
    sale=dict(narrow=True,actor=True,release=True,profit=True)
    cycle=dict(series=True,actor=True,build=True,movement=True)
    for expected,test in enumerate([leg,up,down,narrow,sale,cycle],1):
        assert reason(test)[0]==expected
        assert reason(dict(reversed(list(test.items()))))==reason(test)
        for field in test:
            z={k:v for k,v in test.items() if k!=field}
            if field in ('rise','fall'):assert reason(z)[0]==1
            elif field=='movement' and expected in (2,3):assert reason(z)[0]==expected  # direction still proves motion
            else:assert reason(z)[0]==0,(field,z,reason(z))
    assert reason(dict(narrow,absent=True))!=reason(dict(narrow,unknown_actor=True))
    assert reason(dict(up,start='D',end='A'))[0]==0
    assert reason(dict(sale,profit=False,resell=True))[0]==0
    assert reason(dict(leg,same=True))[0]==0
if __name__=='__main__':
    controlled()
    for group in sys.argv[1:]:
        rows=Path(group+'.txt').read_text().splitlines()
        y=json.loads(Path('key-'+group+'.json').read_bytes())
        assert len(y)==len(rows)
        for i,(q,target) in enumerate(zip(rows,y),1):
            a=predict(q)
            verify(q,a)
            assert a[0]==target,(i,a)
            for x in ('start','end'):
                if target==1:assert x not in a[2]
        print(group,len(y),'matched numbers, spans checked')

import sys,json,tempfile,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from zones import answer
from isolate import attempts
def seals(group):
    for who in ('l','s'):
        for line in Path(f'{group}-{who}.sha256').read_text().splitlines():
            digest,name=line.split()
            assert hashlib.sha256(Path(Path(name).name).read_bytes()).hexdigest()==digest
def read(name):return json.loads(Path(name+'.json').read_bytes())
def first(group,module):
    seals(group)
    data=read(group)
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'out'
        attempts(module,data,p)
        assert p.read_bytes()==Path(group+'-first.jsonl').read_bytes()
        ans=[json.loads(l) for l in p.read_text().splitlines()]
    l,s=read(group+'-l'),read(group+'-s')
    assert len(l)==len(s)==len(data)==len(ans)
    return list(zip(data,ans,l,s))
if __name__=='__main__':
    effects={'U':'Виникає висхідний тренд.','V':'Виникає низхідний тренд.',None:None}
    missed=[]
    for i,(data,y,l,s) in enumerate(first('zones','zones'),1):
        assert [y['term'],y['reason'],y.get('course_effect'),y.get('observed_effect')]==[l[0],l[1],effects[l[2]],l[3]]
        assert y.get('definition',0)==s[0] and effects[s[1]]==y.get('course_effect')
        if [t for j,t in y['references'] if t in 'UVM']!=([s[2]] if s[2] else []):missed.append(i)
        fixed=answer(data)
        assert fixed['phase']==s[0] and fixed['author']==effects[s[1]]
        assert [e['move'] for e in fixed['observations']]==([s[2]] if s[2] else [])
    assert missed==[2,5,8]
    print('10 classifications and reasons, first observed moves missing',missed)
    for n in ['B','R']:
        for z in ['L','W']:
            for actor in ['G','S']:
                for t in ['U','V','M']:
                    for start in [0,2]:
                        nodes=z+actor+n+('H' if n=='B' else 'P')+t
                        e=['0:2','1:2','2/3']
                        y=answer([nodes,e+[f'{start}>4']])
                        assert y['observations'][0]['move']==t
                        assert y['phase']==((4 if n=='B' else 5) if z=='W' and actor=='G' else 0)
                        assert answer([nodes,e])['observations']==[]
    print('48 linked/unlinked controls ok')

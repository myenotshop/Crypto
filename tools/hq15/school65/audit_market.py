"""Independent minute-based check using all minutes, not aggregated prices as input."""
from pathlib import Path
from fractions import Fraction
import hashlib,sys,json,tempfile
def read(name):return json.loads(Path(name+'.json').read_bytes())
def check():
    first=[json.loads(line) for line in Path('market-first.jsonl').read_text().splitlines()]
    places=read('review-ranks')
    results=read('direct')
    names={10:'HH',11:'HL',12:'LH',13:'LL'}
    assert len(first)==3 and all(len(case)==72 for case in first)
    for i,k in enumerate((1,15,1,15,1,15)):
        row=next(r for r in first[i//2] if r[0]==k)
        for rank,(a,b,label),record,fn in zip(places['ranks'][i],places['peer'][i],row[2:],(max,min)):
            assert record[:2]==[a,b] and names[record[2]]==label
            assert a==[j+1 for j,v in enumerate(rank[:4]) if v==fn(rank[:4])]
            assert b==[j+5 for j,v in enumerate(rank[4:]) if v==fn(rank[4:])]
    assert sum(item['total'] for item in results)==216
    assert all(len({x[k] for k in ['total','H','L','timeOK']})==1 for x in results)
    print('6 rank examples consistent. 216 windows in preserved comparison.')
    if len(sys.argv)<2:
        print('Original prices not supplied. Raw comparisons and prefix check skipped.')
        return
    raw=json.loads((Path(sys.argv[1])/'bars.json').read_bytes())
    assert len(raw)==3
    for i,(rows,answers,meta) in enumerate(zip(raw,first,read('market'))):
        assert len(rows)==360 and hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest()==meta['sha256']
        for tf,close,h,l in answers:
            end=(close-meta['start'])//60
            assert 0<end<=360 and end%(8*tf)==0 and close==rows[end-1][0]+60
            for col,op,answer in [(2,max,h),(3,min,l)]:
                vals=[Fraction(r[col]) for r in rows[end-8*tf:end]]
                v,w=op(vals[:4*tf]),op(vals[4*tf:])
                idx=sorted({1+j//tf for j,x in enumerate(vals) if x==(v if j<4*tf else w)})
                n=(10 if col==2 else 11) if w>v else (12 if col==2 else 13) if w<v else 0
                assert answer==[[j for j in idx if j<5],[j for j in idx if j>=5],n,'higher' if w>v else 'lower' if w<v else 'equal']
                if tf in (1,15) and end==tf*8:
                    levels=[op(vals[j:j+tf]) for j in range(0,len(vals),tf)]
                    ranks=''.join(str(sorted(set(levels)).index(x)+1) for x in levels)
                    assert ranks==places['ranks'][2*i+int(tf==15)][col-2]
    print('All timestamps, indices, labels, ties and peer inputs match the three original windows.')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from prices import stream
    from run_prices import run
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/'replay'
        run(sys.argv[1],out)
        assert out.read_bytes()==Path('market-first.jsonl').read_bytes()
    for rows,answers in zip(raw,first):
        for m in sorted({(r[1]-rows[0][0])//60 for r in answers}):
            prefix=[r for r in answers if r[1]<=rows[0][0]+m*60]
            assert list(stream(rows[:m]))==prefix
            changed=rows[:m]+[[r[0],'1','2','1','2'] for r in rows[m:]]
            assert [x for x in stream(changed) if x[1]<=rows[0][0]+m*60]==prefix
    print('All available prefixes unchanged with future data removed or replaced.')
if __name__=='__main__':check()

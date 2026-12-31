"""Synthetic end-to-end check on generated data, with no market data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, csv, json, random
here=Path(__file__).resolve().parent
def read(path):
    with path.open() as f: return list(csv.DictReader(f))
with TemporaryDirectory() as tmp:
    dest=Path(tmp)
    rnd=random.Random(12345678)
    for coin in ('LINK','ETH','SOL','BTC','XRP'):
        for older in [True,False]:
            b={k:[] for k in 'tohlcv'}
            x=12000
            for j in range(8000):
                y=x+rnd.randint(-65,65)
                bar=[1798675200+(j-8000-8000*older)*900,x,max(x,y)+rnd.randint(0,16),min(x,y)-rnd.randint(0,16),y,12]
                for k,v in zip('tohlcv',bar): b[k].append(v)
                x=y
            (dest/(('older' if older else '')+coin+'15m.json')).write_text(json.dumps(b))
    for script in [here/'pierce_split.cjs',here.parent/'round2'/'at_p.cjs']:
        subprocess.run(['node',script,dest,dest,'--partial'],check=True)
    pairs={(r['scope'],r['test']):r for r in read(dest/'first_pair.csv') if r['tf']=='15m'}
    out=read(dest/'pierce_split.csv')
    assert len(out)==9
    for r in out:
        for suffix,k in [('2','base'),('3','close3')]:
            ref=pairs[r['block'],k]
            assert r['n']==ref['n'] and r['filled'+suffix]==ref['filled']
            if r['cost_side_bp']!='0':
                assert abs(float(r['bp'+suffix])-float(ref['net'+r['cost_side_bp']+'_bp_event']))<.000006
            else:
                a=float(ref['gross_bp_fill'])*int(ref['filled'])/int(ref['n'])
                assert abs(float(r['bp'+suffix])-a)<.000006
        assert abs(float(r['time'])+float(r['filter'])-float(r['total']))<.000002
        assert abs(float(r['filter'])-float(r['skip'])-float(r['rematch']))<.000002
    print('OK, 9 rows, 18 endpoint comparisons')

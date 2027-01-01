"""Replay synthetic cases only. Run python3 -B review/synthetic.py from tools/risk01."""
import csv
import io
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import stress


def main():
    if stress.fair():
        raise SystemExit('S1 failed')
    jobs = [(m,s) for m in stress.MARKETS for s in range(10)]
    assert len(jobs)==60 and len(stress.SETTINGS)==140
    payload = [(j,None,range(140)) for j in jobs]
    raw = (ROOT/'stress.csv').read_bytes().splitlines(keepends=True)
    reference = b''.join(line for line in raw if not line.startswith(b'history,'))
    with ProcessPoolExecutor(8) as pool:
        out=io.StringIO()
        writer=csv.writer(out,lineterminator='\n')
        writer.writerow(stress.HEAD)
        for batch in pool.map(stress.work,payload):
            writer.writerows(batch)
        if out.getvalue().encode() != reference:
            raise SystemExit('S5 failed')
        print('S5: 8400 synthetic rows match byte for byte',flush=True)
        rows=list(csv.DictReader(io.StringIO(out.getvalue())))
        stored={(r['market'],int(r['path']),int(r['setting'])):list(r.values()) for r in rows}
        rnd=random.Random(1901)
        sample=[(m,rnd.randrange(10),i) for m in stress.MARKETS for i in rnd.sample(range(140),6)]
        checks=list(pool.map(stress.compare,[((m,s),None,i,stored[m,s,i]) for m,s,i in sample]))
        assert all(same and not errors and again for _,_,same,errors,again,_ in checks)
        print('S2/S3:',len(checks),'runs,',sum(c[-1] for c in checks),'lines OK')
        for dd in ('10','25','50'):
            over=[max(float(r['over']) for r in rows if r['drawdown']==dd and r['market']==m)
                  for m in ('fair','gaps')]
            print('S4: limit',dd,'fair / gaps',*over)
            assert over[0] < over[1]
        output=io.StringIO()
        writer=csv.writer(output,lineterminator='\n')
        writer.writerow(['market','path','trade','exposure',*stress.COLUMNS])
        cases=[(m,i) for m in ('fair','edge','gaps','crowd') for i in range(10,30)]
        for batch in pool.map(stress.sized,cases):
            writer.writerows(batch)
        assert output.getvalue().encode()==(ROOT/'exposure.csv').read_bytes()
        sample=list(csv.DictReader(io.StringIO(output.getvalue())))
        crowd=[r for r in sample if r['market']=='crowd' and r['exposure']=='100']
        assert len(crowd)==80 and not any(int(r['ruined']) for r in crowd)
        print('S6: 1280 matches, crowd at 100%:',len(crowd),'runs,',
              sum(int(r['trades'])>0 for r in crowd),'with trades, no ruin')


if __name__=='__main__':
    main()

"""Independent integrity and risk checks on the negative control, no execution."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
def verify():
    for row in (ROOT/'SHA256SUMS').read_text().splitlines():
        pin,path=row.split('  ',1)
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=pin:
            raise ValueError('File changed: '+path)

def audit():
    verify()
    from guard import check
    from gate import T,M,A,require,dump
    from compare import run
    from risk import reserve,dual
    rows,result=run()
    require(dump(result)+'\n'==(ROOT/'results/result.json').read_text(),'summary')
    require(''.join(dump(r)+'\n' for r in rows)==(ROOT/'results/attempts.jsonl').read_text(),'rows')
    require(dump(dict(dual=dual(),partial=reserve()))+'\n'==(ROOT/'cash.json').read_text(),'cash')
    # Never pass a future price, label or simulated outcome to the loss guard.
    plans=json.loads((ROOT/'plans.json').read_text())
    evidence={}
    for k,v in plans.items():
        for m,p in v['plans'].items():
            if p['take']:
                evidence[k+'/'+m]=check(symbol=A,price=p['price'],at=p['t'],end=T+5*M,
                    fee=7,budget=100,free=15000,reserved=0)
    require(evidence and not any(r['fits'] for r in evidence.values()),'risk gate')
    return dict(fixture_only=True,checks=evidence)

if __name__=='__main__':print(json.dumps(audit(),sort_keys=True))

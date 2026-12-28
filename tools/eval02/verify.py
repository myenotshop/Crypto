import math, json, hashlib
from pathlib import Path
data=json.loads(Path('final.json').read_bytes())
assert hashlib.sha256(Path('eval02.py').read_bytes()).hexdigest()==data['code_sha256']
rows=data['rows']
assert len(set((r['world'],r['method'],r['alt']) for r in rows))==len(rows)==24
tail=0.05/24
def cdf(n,k,p):
    logp,logq=math.log(p), math.log1p(-p)
    return math.fsum(math.exp(math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*logp+(n-i)*logq) for i in range(k+1))
errors=[]
for r in rows:
    k,n,b=r['event'],r['n'],r['bound']
    assert n==5000 and r['rate']==k/n
    assert r['open']+r['reject']+r['win']+r['stop']==n and sum(r['stops'])==r['stop']
    assert k==(r['win']-r['wrong_wins'] if r['alt'] else r['win'])
    if r['alt']: assert r['useful_picks']>=k
    errors.append(abs((cdf(n,n-k,1-b) if r['alt'] else cdf(n,k,b))-tail))
    assert r['passed']==(b>=.80 if r['alt'] else b<=.05)
assert max(errors)<1e-10
for i in range(0,16,2):
    assert rows[i]['trace_sha256']==rows[i+1]['trace_sha256']
assert data['accepted']==all(r['passed'] for r in rows if r['method']=='bounded_gaps')
print('24 bounds, max abs error',max(errors), 'failed main:',[(r['world'],r['alt']) for r in rows if not r['passed'] and r['method']=='bounded_gaps'])

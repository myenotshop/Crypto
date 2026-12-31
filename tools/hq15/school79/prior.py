"""Retrospective audit of archived traces only, never import pupil code."""
import hashlib,json,re
from pathlib import Path
path=Path(__file__).resolve().parent.parent/'school57'/'ledger.json'
raw=path.read_bytes()
if hashlib.sha256(raw).hexdigest()!='1b8841c5b6dc5ffaa04844215ee76f06bbdb9d5c56dc57f1867aa6f1041ac935':raise ValueError('ledger changed')
records=json.loads(raw)
if len(records)!=34 or any(r['structural_role_verified'] is not False for r in records):raise ValueError('check roles')
def first(seq,pattern):
    m=re.search(pattern,seq)
    return m.end() if m else '-'
print('row\tprior_group\tconsecutive_close\tcumulative_close\tall_bodies\ttrace')
for ix,r in enumerate(records,1):
    seq=r['trace']
    if set(seq)-set('XBWR.T'):raise ValueError('unknown gap or equality')
    scenarios=[first(seq,p) for p in ('[XB]{3}','[XB](?:[^XB]*[XB]){2}','[XBR](?:[^XBR]*[XBR]){2}')]
    if len(set(scenarios))>1:print(ix,r['group'],*scenarios,seq,sep='\t')

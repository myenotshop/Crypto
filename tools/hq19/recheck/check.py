"""Проверить опубликованные ответы на месте, без рынка, сети, дополнительных библиотек и повторного экзамена."""
from pathlib import Path
from hashlib import sha256
import json,re
D=Path(__file__).resolve().parent
def rows(name):return [json.loads(x) for x in (D/(name+'.jsonl')).read_text().splitlines()]
def digest(name):return sha256((D/name).read_bytes()).hexdigest()
for p,t,a,k,expect,n,ok in [
 ('2','questions2','first','key','72013f30ebe938ab020f37ef2b35f1bc272fcbe42eb161d0bcc860c1fef1406e',1659,1636),
 ('3','tasks3','answers3','key3','dbba27a4482f790d57db0a71e1fe4fabc651d8f865f145abdfc963096bad9782',1473,1469),
 ('4','tasks4','answers4','key4','c96eb5b62f44afbb183b4fea50d871fb45d9c8b32e039474bed52be878fdd7ca',443,443)]:
 assert digest(k+'.jsonl')==(D/('sealed'+p+'.sha256')).read_text().strip()
 assert digest(a+'.jsonl')==expect
 assert digest(t+'.jsonl') in (D/('prepare.log' if p=='2' else 'pre'+p+'.log')).read_text()
 seen=set();count=0
 for (i,*_),(j,y),(h,z) in zip(rows(t),rows(a),rows(k),strict=True):
  assert i==j==h and i not in seen
  seen.add(i);count+=y==z
 assert len(seen)==n and count==ok
 print(a,count,n,round(count*100/n,3))
for name,n in [('trace',2324),('episodes',137),('cards',89)]:
 assert [int(x.split('\t')[0]) for x in (D/(name+'.tsv')).read_text().splitlines()[1:]]==list(range(1,n+1))
cuts=re.findall(r'^\| (\d+)–(\d+) \|',(D/'reading.md').read_text(),re.M)
assert [i for x,y in cuts for i in range(int(x),int(y)+1)]==list(range(1,2325))
print('address continuity ok',len(cuts),'sections')

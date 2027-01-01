"""Сравнить именно запрошенный номер кадра с журналом. Упоминание другого PNG в реплике помечается отдельно."""
import csv,sys,json,re,hashlib,collections
from pathlib import Path
d=Path(__file__).parent
base=Path(sys.argv[1])
def table(p):return list(csv.DictReader(p.open(),delimiter='\t'))
need=table(Path('repeat19/missing.tsv'));views=table(base/'tools/hq19/l1_4/gate/screen65.tsv')
assert len(need)==len(views)==65
sides={};zoom={}
for side,title in zip('AB',('Claude Code','Codex')):
 parts=[r[title] for p in base.glob('учебная-база/видео-разборы/v2/parts/*/*.json') for r in json.load(p.open()) if r.get(title)]
 sides[side]={f[0] for r in parts for f in r['shown']};zoom[side]={f for r in parts for f in r['zoom']}
hashes=json.load((base/'frameset/index.json').open())['frame_hashes']
assets={hashlib.sha256(p.read_bytes()).hexdigest() for sub in ('frameset/frames','stills/cache','evid/frames','received/frames') for p in (base/sub).glob('*.png')}
counts=collections.Counter();priority={302,343,421,545,590,735,942,952,963,1009,1020,1027,1052,1224,1276,1843,2089}
with (d/'status65.tsv').open('w') as out:
 print('эпизод','SRT','кадр','в_показе_номер','увеличение_номер','описание_номера','описание_реплики','байты_SHA256','приоритет_17',sep='\t',file=out)
 for x,y in zip(need,views,strict=True):
  assert x['№']==y['№'];n=int(x['кандидат_кадр_60fps']);digest=x['SHA256_из_описи']
  assert hashes[str(n)]==digest and int(x['начало_мс'])*60<=n*1000<int(x['конец_мс'])*60
  v=[''.join(k for k in 'AB' if n in z[k]) or '-' for z in (sides,zoom)]
  v+=[''.join(k for k in 'AB' if re.search(r'(?:^| ‖ )'+str(n)+r': ',y[k+'_внутри'])) or '-',y['вывод'],'да' if digest in assets else 'нет']
  counts.update(enumerate(v))
  print(x['эпизод'],x['№'],n,*v,int(int(x['№']) in priority),sep='\t',file=out)
print(len(assets),'PNG');print(counts)

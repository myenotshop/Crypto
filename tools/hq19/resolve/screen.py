"""Проверить показ обеих сторон возле реплик, с раздельным указанием границы титра."""
import json,re,hashlib
from pathlib import Path
parts=Path('vault/учебная-база/видео-разборы/v2/parts')
for f in sorted(parts.glob('*/*.json')):
 for rec in json.load(f.open()):
  for k in ('Claude Code','Codex'):
   a=rec.get(k)
   if not a:continue
   if any(any(lo<=q[0]<=hi for lo,hi in ((224370,224573),(233280,233520),(315030,315120))) for q in a['shown']):
    print(f.name,k,a['first'],a['last'],a['zoom'])
    o=a['observations']
    print(' || '.join(m[0] for m in re.finditer(r'.{0,83}(?:GER.?40|2334\d\d|31503\d|5 минут|5 мин|5м|M5|5m).{0,97}',o,re.I))[:430] or o[:140])
index=json.load(open('vault/frameset/index.json'))['frame_hashes']
for n in [224371,224455,224573]:
 f=Path('vault/frameset/frames/f%08d.png'%n)
 assert hashlib.sha256(f.read_bytes()).hexdigest()==index[str(n)]
 print(n,index[str(n)])

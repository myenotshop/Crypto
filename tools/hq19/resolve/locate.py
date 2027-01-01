"""Только локальная проверка. Пишет число совпадений с описью, без имён частных файлов."""
import json,hashlib,csv,zipfile,re,base64
from pathlib import Path
from receive import inventory
need,video=inventory(Path('vault'))
hashes=json.load(open('vault/frameset/index.json'))['frame_hashes']
reverse={h:int(k) for k,h in hashes.items()}
assert len(reverse)==len(hashes)
seen=set()
def check(b):
 if not b.startswith(b'\x89PNG\r\n\x1a\n'):return
 n=reverse.get(hashlib.sha256(b).hexdigest())
 if n is not None:seen.add(n)
for p in Path('.').rglob('*.png'):
 if p.stat().st_size<32*1024**2:check(p.read_bytes())
print('direct',len(seen))
for p in Path('vault').rglob('*.zip'):
 if 'chartcache' in p.parts or not zipfile.is_zipfile(p):continue
 with zipfile.ZipFile(p) as z:
  for x in z.infolist():
   if x.filename.lower().endswith('.png') and x.file_size<32*1024**2:check(z.read(x))
print('including archives',len(seen))
for p in Path('vault').rglob('L1-Original.html'):
 data=re.findall(rb'data:image/png;base64,([A-Za-z0-9+/=]+)',p.read_bytes())
 for b in data:check(base64.b64decode(b))
 print('embedded PNG',len(data))
print('indexed',len(hashes),'available',len(seen),'main',sorted(n for n in seen&need.keys() if need[n][2]=='65'),'additional',sorted(n for n in seen&need.keys() if need[n][2]=='extra'))

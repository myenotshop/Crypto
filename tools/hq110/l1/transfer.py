"""Аргументы: архив сборщика, исходная опись, каталог с 73 PNG, index.tsv передачи."""
from pathlib import Path
import zipfile,json,csv,hashlib,sys
if not __debug__:raise RuntimeError('Не отключайте проверки')
kit,idx,folder,tsv=map(Path,sys.argv[1:])
def sha(data):return hashlib.sha256(data).hexdigest()
assert sha(kit.read_bytes())=='e395c6e5df834c4e9299340c8c77bf82e1b060242289194ac12bd8f4ec8b6a7d'
with zipfile.ZipFile(kit) as z: data=z.read('frames.json')
assert sha(data)=='c71ba532a90d915efb42d5d0c29efc057c203adcf66ef2b89a761c0609a54d6a'
assert sha(idx.read_bytes())=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'
original=json.loads(idx.read_bytes())['frame_hashes']
want=json.loads(data)
rows=list(csv.DictReader(tsv.open(encoding='utf8'),delimiter='\t'))
assert len(original)==16673 and len(want)==len(rows)==len({r['SRT'] for r in rows})==73
assert {r['frame'] for r in rows}==set(want)
extras=[]
for i,r in enumerate(rows):
 k=r['frame'];n=int(r['SRT']);p=folder/('f%08d.png'%int(k))
 assert p.name==r['filename'] and not p.is_symlink()
 h,srt,group=want[k]
 assert n==srt and sha(p.read_bytes())==h==original[k]==r['sha256']
 assert (group=='65')==(i<65)
 if i>=65:extras.append(n)
assert extras==[189,1003,1134,1253,1738,2154,2275,2308]
print('SHA256 + SRT + frame: 73/73; 65 +',extras)

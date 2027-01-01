"""Принять только запрошенные файлы из архива. Никакого запуска содержимого, перезаписи или извлечения по путям автора ZIP."""
import csv,hashlib,json,sys,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def accept(archive,folder,want,video):
 names={'frames/f%08d.png'%k:k for k in want}
 with zipfile.ZipFile(archive) as z:
  entries=z.infolist()
  if len(entries)>len(names)+1 or len(set(z.namelist()))!=len(entries):raise ValueError('duplicate or excessive entries')
  if any(i.filename not in names.keys()|{'report.json'} or i.file_size>=32*1024**2 for i in entries):raise ValueError('unexpected entry')
  if z.getinfo('report.json').file_size>32768:raise ValueError('oversize report')
  report=json.loads(z.read('report.json'))
  if report['video_reference']!=video:raise ValueError('video')
  ids=report['ok']+report['missing']+report['different']
  if not all(type(k)==int for k in ids) or sorted(ids)!=sorted(want):raise ValueError('inventory')
  if sorted(report['ok'])!=sorted(names[x] for x in z.namelist() if x in names):raise ValueError('entries')
  for k in report['ok']:
   b=z.read('frames/f%08d.png'%k)
   if not b.startswith(b'\x89PNG\r\n\x1a\n') or sha(b)!=want[k][0]:raise ValueError(k)
  folder.mkdir(exist_ok=True,parents=True)
  for k in report['ok']:
   p=folder/('f%08d.png'%k)
   if p.exists():
    if p.is_symlink() or sha(p.read_bytes())!=want[k][0]:raise FileExistsError(p)
   else:
    with p.open('xb') as out:out.write(z.read('frames/'+p.name))
 return report
def inventory(root):
 index=json.load((root/'frameset/index.json').open())
 want={int(t['кадр']):(index['frame_hashes'][t['кадр']],int(t['SRT']),'65') for t in csv.DictReader(Path(__file__).with_name('status65.tsv').open(),delimiter='\t')}
 assert len(want)==65
 for k,n in zip([32090,190759,214840,233434,315077,383045,402824,408607],[189,1003,1134,1253,1738,2154,2275,2308]):
  want[k]=(index['frame_hashes'][str(k)],n,'extra')
 assert len(want)==73
 return want,index['video']
if __name__=='__main__':
 root=Path(sys.argv[1]);want,video=inventory(root)
 r=accept(sys.argv[2],root/'received/frames',want,video)
 for group in ('65','extra'):
  for status in ('ok','missing','different'):
   print(group,status,'SRT',[want[k][1] for k in r[status] if want[k][2]==group])

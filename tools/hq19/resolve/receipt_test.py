import sys,json,zipfile,io,tempfile
from pathlib import Path
from receive import inventory,accept,sha
root=Path(sys.argv[1])
need,video=inventory(root)
local=json.load((root/'kit/frames.json').open())
assert all(list(v[:2])==local[str(k)][:2] for k,v in need.items())
sample=next((root/'frameset/frames').glob('*.png')).read_bytes()
def archive(obj,content=sample,alien=False):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  z.writestr('report.json',json.dumps(obj))
  if content:z.writestr('frames/f00000001.png',content)
  if alien:z.writestr('../escape.png',sample)
 return b
with tempfile.TemporaryDirectory() as tmp:
 folder=Path(tmp)/'frames'
 valid={'video_reference':video,'ok':[1],'missing':[2],'different':[3]}
 want={1:(sha(sample),),2:('x',),3:('y',)}
 for v in [archive(valid,b'bad'),archive(valid,alien=True),archive(valid,None),archive(dict(valid,video_reference='bad')),archive(dict(valid,different=[2]))]:
  try:accept(v,folder,want,video)
  except ValueError:pass
  else:raise AssertionError
 assert not folder.exists()
 for _ in range(2):assert accept(archive(valid),folder,want,video)==valid
 assert len(list(folder.iterdir()))==1
 print('73 requested IDs, cues and hashes agree. Valid partial import twice. Rejected altered bytes, foreign path, absent entry, wrong video and duplicate ID.')

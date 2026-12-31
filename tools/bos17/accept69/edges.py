from alignment import *
from pathlib import Path
from audit import rows
T=rows(Path('complete.tsv'))
parts=[(int(a),int(b)) for p,a,b,*_ in T if p=='1']
srt=sources(Path(sys.argv[1]))
lines=Path(sys.argv[1]).read_text().strip().split('\n\n')
out=[]
for i,(a,b) in enumerate(srt,1):
 if not any(x<=a and b<=y for x,y in parts):
  print(i,lines[i-1].splitlines()[-1])
  out.append((i,a-10400,b+10400))
import json
print(json.dumps(out))
print(len(out),sum(b-a for _,a,b in out)/16000)

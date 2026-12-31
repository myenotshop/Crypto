"""Repeat the geometry check on lesson pictures, not a classifier of trading signals."""
from pathlib import Path
from itertools import groupby
import sys,subprocess,json,zipfile,hashlib
from PIL import Image
from checklist import *
src,images,audio,pack=map(Path,sys.argv[1:])
def run(*args):return subprocess.check_output([sys.executable,'-B',*args],text=True)
print(run(here.parent/'school61/verify_sources.py',src,images),end='')
pics=read(here.parent/'school61/illustrations.json')
def series(xs):return [(v[0],v[-1]) for _,g in groupby(enumerate(xs),lambda t:t[1]-t[0]) if (v:=[i for j,i in g])]
with Image.open(images/pics[0][0]) as pic:
    grey=pic.convert('L')
    cand=series([x for x in range(470) if grey.crop((x,170,x+1,890)).getextrema()[0]<190])
    must(len(cand)==17,'D crop changed')
    print('visible D columns',len(cand))
with Image.open(images/pics[1][0]) as pic:
    grey=pic.convert('L')
    def markers(x):
        # First two horizontal strokes intersecting each measurement arrow.
        spans=series([y for y in range(155,900) if sum(grey.getpixel((k,y))<205 for k in range(x-10,x+11))>=15])
        return [sum(a)/2 for a in spans[:2]]
    for i,j,caption in ((413,517,70),(616,718,50),(1552,1610,30),(1702,1827,20)):
        a,b=markers(i)
        c,d=markers(j)
        print('label',caption,'coordinate pairs',a,b,c,d,'drawing only',round(100*(d-c)/(b-a),1))
exp=read(src/'учебная-база/оригиналы.json')
for sec,kind in [('02.2',['T','IT','T']),('02.3',['T','IT','IT'])]:
    u,=[t for t in exp if t['number']==sec]
    pattern=[''.join('I' if 'path' in p else 'T' for p in m['parts']) for m in u['messages']]
    must(pattern==kind,'unexpected order')
    print(sec,pattern)
out=run(here/'trace_source.py',src,audio)
must(out==(here/'cue_index.json').read_text(),'audio or coverage changed')
c=json.loads(out)
with zipfile.ZipFile(pack) as z:
    raw=z.read('index.json')
    must(hashlib.sha256(raw).hexdigest()=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index changed')
    index=json.loads(raw)
    print('selected within two windows',sum(any(a<=t<b for a,b in c['windows_ms']) for t in index['selected'].values()))
old=read(here.parent/'school67/cue_index.json')
for n in [397,402,518]:
    hit=next(read(here.parent/f'school{i}/cue_index.json')['records'][str(n)] for i in [66,67] if str(n) in read(here.parent/f'school{i}/cue_index.json')['records'])
    must(any(a<=hit[1]<hit[2]<=b for a,b in old['windows_ms']),'outside listened span')
    print('earlier audio check 67',n,hit[1:3])
print('addressed',c['addressed'],'next',c['next_unmapped'],'remaining outside old map',c['outside_not_yet_routed'])

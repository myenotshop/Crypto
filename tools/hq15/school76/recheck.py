"""Check source identities, coverage and selected frames. No video jobs."""
from pathlib import Path
import sys,hashlib,json,subprocess,zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'school74'))
from checklist import must
here=Path(__file__).resolve().parent
src,audio,pack=map(Path,sys.argv[1:])
def run(*args):return subprocess.check_output([sys.executable,'-B',*args],text=True)
out=run(here/'trace_source.py',src,audio)
must(out==(here/'cue_index.json').read_text(),'audio or coverage changed')
c=json.loads(out)
with zipfile.ZipFile(pack) as z:
    raw=z.read('index.json')
    must(hashlib.sha256(raw).hexdigest()=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index changed')
    index=json.loads(raw)
    samples=sorted((t,n) for n,t in index['selected'].items() if any(a<=t<b for a,b in c['windows_ms']))
    must(len(samples)==38,'sample count')
    for t,n in samples:
        name=f'frames/f{int(n):08}.png'
        must(z.namelist().count(name)==1 and hashlib.sha256(z.read(name)).hexdigest()==index['frame_hashes'][n],name)
        print(n,t,[k for k,(ix,a,b,heard) in c['records'].items() if a<=t<b])
print('addressed',c['addressed'],'next',c['next_unmapped'],'remaining outside old map',c['outside_not_yet_routed'])
from PIL import Image
import io
with zipfile.ZipFile(pack) as z:
    for n,level,columns,want in [(271385,677,[1269,1289,1310],[(493,755),(493,640),(640,863)]),(271455,591,[1229,1249,1269],[(407,668),(407,553),(553,777)])]:
        im=Image.open(io.BytesIO(z.read(f'frames/f{n:08}.png'))).convert('L')
        levels=[v for v in range(510,701) if max(im.getpixel((i,v)) for i in range(1050,1130))<135]
        must(levels==[level],'line')
        boxes=[]
        for x in columns:
            edges=[v for v in range(360,940) if im.getpixel((x,v))<106]
            must(len(edges)==2,'unexpected edge')
            boxes.append(tuple(edges))
        must(boxes==want and boxes[0][0]<level<boxes[0][1] and boxes[1][1]<level and boxes[2][0]<level<boxes[2][1],'bodies')
        print(n,level,boxes,'cross / above / cross')

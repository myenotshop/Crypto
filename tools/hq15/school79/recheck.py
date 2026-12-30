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
    must(len(samples)==65,'sample count')
    for t,n in samples:
        name=f'frames/f{int(n):08}.png'
        must(z.namelist().count(name)==1 and hashlib.sha256(z.read(name)).hexdigest()==index['frame_hashes'][n],name)
        print(n,t,[k for k,(ix,a,b,heard) in c['records'].items() if a<=t<b])
print('addressed',c['addressed'],'next',c['next_unmapped'],'remaining outside old map',c['outside_not_yet_routed'])
from PIL import Image
import io
must(run(here/'timeline.py',src,pack)==(here/'timeline.tsv').read_text(),'coverage mismatch')
rows=[s.split('\t') for s in (here/'timeline.tsv').read_text().splitlines()[1:]]
must([int(r[0]) for r in rows]==list(range(1,2325)) and all(r[3]!='-' for r in rows),'missing')
must(c['previously_outside_links']==390 and c['outside_not_yet_routed']==0,'old map')
for mode in ('full','partial','none'):
    sub=[r for r in rows if r[4]==mode]
    print(mode,len(sub),'has sample',sum(r[5]!='-' for r in sub))
must(all(r[5]=='-' for r in rows[1782:1832]),'revisit HL exception')
with zipfile.ZipFile(pack) as z:
    im=Image.open(io.BytesIO(z.read('frames/f00366318.png'))).convert('L')
    boxes=[]
    for x in (1235,1246,1258,1270,1281,1293,1304):
        edge=[y for y in range(500,944) if im.getpixel((x,y))<118]
        must(len(edge)==2,'unexpected edge')
        boxes.append(tuple(edge))
    must(boxes==[(596,718),(596,701),(694,701),(694,783),(651,783),(651,665),(637,665)],'body ranges')
    must(boxes[-1][1]==boxes[-2][1] and boxes[-1][0]<boxes[-2][0],'no body gap')
    print('366318 body rows',boxes)
    must(all(im.getpixel((x,y))<118 for x in (1291,1302) for y in range(620,637)),'upper wick rows')
    print('366318 upper wicks overlap y620–636')
# Remaining study windows include context. They are not complete until heard.
todo=[]
for k,a,b,ref,mode,frames in rows:
    if mode=='full':continue
    a,b=map(int,(a,b))
    if not todo or a-todo[-1][1]>2500 or b-todo[-1][0]>65000:todo.append([a,b,[]])
    todo[-1][1]=b
    todo[-1][2].append(k)
must(sum(len(v) for a,b,v in todo)==589,'pending count')
print('pending audio only',len(todo),'groups, window limits in ms, missing ids only')
for a,b,ids in todo:print(max(0,a-700),b+700,','.join(ids))
retro=run(here/'prior.py')
must(retro==(here/'prior.tsv').read_text(),'prior audit changed')
must([int(r.split('\t')[0]) for r in retro.splitlines()[1:]]==[7,11,21,24,30,32],'prior audit rows')
print('old rows with different outcomes or times',6,'of',34)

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
    must(len(samples)==163,'sample count')
    for t,n in samples:
        name=f'frames/f{int(n):08}.png'
        must(z.namelist().count(name)==1 and hashlib.sha256(z.read(name)).hexdigest()==index['frame_hashes'][n],name)
        print(n,t,[k for k,(ix,a,b,heard) in c['records'].items() if a<=t<b])
print('addressed',c['addressed'],'next',c['next_unmapped'],'remaining outside old map',c['outside_not_yet_routed'])

# Local measurements on verified images only. Ignore guide rows outside each body.
import io
from PIL import Image
with zipfile.ZipFile(pack) as z:
    for n,level,line,cols,ys,want in [
        (289758,864,(930,1150),[1272,1288,1303,1319],(720,999),[(817,839),(839,877),(877,915),(734,915)]),
        (290007,808,(930,1150),[1274,1289,1305,1319],(675,940),[(762,783),(783,821),(821,859),(678,859)]),
        (294831,671,(1170,1300),[1350,1361,1373,1383],(531,898),[(538,545),(538,677),(677,694),(694,823)])]:
        im=Image.open(io.BytesIO(z.read(f'frames/f{n:08}.png'))).convert('L')
        levels=[y for y in range(level-5,level+6) if max(im.getpixel((x,y)) for x in range(*line))<135]
        must(levels==[level],'level')
        boxes=[]
        for x in cols:
            edges=[y for y in range(*ys) if im.getpixel((x,y))<118]
            must(len(edges)==2,'edge count')
            boxes.append(tuple(edges))
        must(boxes==want,'body geometry')
        must(boxes[0][1]<level and boxes[1][0]<level<boxes[1][1] and boxes[2][0]>level,'first two')
        must((boxes[3][0]<level<boxes[3][1]) if n!=294831 else (boxes[3][0]>level),'third')
        print(n,'level',level,'bodies',boxes)
def during(i):
    _,a,b,_=c['records'][str(i)]
    return {int(n) for t,n in samples if a<=t<b}
must(all(not during(i) for i in range(1576,1590)), 'revisit BOS timing')
must(289758 in during(1608) and 290007 in during(1609),'later BOS views')
must(294138 in during(1635) and 294627 in during(1638) and 294831 in during(1640),'CONF sequence')
must(295207 in during(1642) and 295786 in during(1647),'reference shift')
must(304250 in during(1688) and not during(1697),'later LH, no synced 1697')
print('direct sample in cue',len([i for i in c['records'] if during(i)]),'of',len(c['records']))
from timeline import timing, merge
must(run(here/'timeline.py',src,pack)==(here/'timeline.tsv').read_text(),'ledger mismatch')
must(merge([(4,7),(0,5),(7,8),(9,10)])==[[0,8],[9,10]],'double-counted overlap')
must([timing(7,10,t) for t in (6,7,9,10)]==['before','during','during','later'],'boundary')
for args in [(10,10,11),(4,8,None),(5,6,-1)]:
    try:timing(*args)
    except (ValueError,RuntimeError,AssertionError):pass
    else:raise ValueError('invalid interval accepted')
for cue,n,expected in [(1587,289758,'later'),(1589,290007,'later'),(1640,294831,'during'),(1697,304250,'before')]:
    _,a,b,_=c['records'][str(cue)]
    must(timing(a,b,index['selected'][str(n)])==expected,'incorrect sample relation')
    print(cue,n,expected)
rows=[s.split('\t') for s in (here/'timeline.tsv').read_text().splitlines()[1:]]
for mode in ('full','partial','none'):
    sub=[r for r in rows if r[4]==mode]
    print(mode,len(sub),'notes',sum(r[3]!='-' for r in sub),'has sample',sum(r[5]!='-' for r in sub))

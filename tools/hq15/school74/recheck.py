"""Check identities, ordering and eight line samples. No models or video jobs."""
from checklist import *
from PIL import Image
import subprocess, zipfile
src,images,audio,pack=map(Path,sys.argv[1:])
def run(*args):return subprocess.check_output([sys.executable,'-B',*args],text=True)
print(run(here.parent/'school61/verify_sources.py',src,images),end='')
pics=read(here.parent/'school61/illustrations.json')
with Image.open(images/pics[6][0]) as pic:
    keys=[(230,421),(440,275),(660,150),(890,441),(1080,517),(1240,584),(1450,706),(1525,416)]
    must([pic.getpixel(k)[:3] for k in keys]==[(128,25,34)]*8,'line samples')
    print('8 line samples RGB 128 25 34')
for u in read(src/'учебная-база/оригиналы.json'):
    sec=u['number']
    patterns={'02.5':['T','IT','IT','IT'],'02.6':['T','IT','T'],'02.7':['T']}
    if sec not in patterns:continue
    got=[''.join('I' if 'path' in p else 'T' for p in m['parts']) for m in u['messages']]
    must(got==patterns[sec],'message order')
    print(sec,got)
out=run(here/'trace_source.py',src,audio)
must(out==(here/'cue_index.json').read_text(),'audio or coverage changed')
c=json.loads(out)
with zipfile.ZipFile(pack) as z:
    raw=z.read('index.json')
    must(hashlib.sha256(raw).hexdigest()=='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca','index changed')
    index=json.loads(raw)
    samples=sorted((t,n) for n,t in index['selected'].items() if any(a<=t<b for a,b in c['windows_ms']))
    must(len(samples)==29,'sample count')
    for t,n in samples:
        name=f'frames/f{int(n):08}.png'
        must(z.namelist().count(name)==1 and hashlib.sha256(z.read(name)).hexdigest()==index['frame_hashes'][n],name)
        print(n,t,[k for k,(ix,a,b,heard) in c['records'].items() if a<=t<b])
print('addressed',c['addressed'],'next',c['next_unmapped'],'remaining outside old map',c['outside_not_yet_routed'])

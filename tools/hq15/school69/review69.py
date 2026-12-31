"""Recheck source selection, hashes, timing, accepted earlier readings and pending gates."""
from evidence69 import *
import zipfile,subprocess
source,flac,pack=map(Path,sys.argv[1:])
content,claims=build()
must(content==(here/'reading.md').read_text(),'reading')
must(claims==read(here/'receipts.json'),'receipts')
must(check(source,'check')==2,'unexpected acceptance')
def script(name,*args):
    return subprocess.check_output([sys.executable,'-B',here/name,*args],text=True)
must(script('trace_source.py',source,flac)==(here/'cue_index.json').read_text(),'index')
raw=read(here/'cue_index.json')
with zipfile.ZipFile(pack) as z:
    manifest=json.loads(z.read('index.json'))
    must(manifest['video']==read(here.parent/'school53/verified.json')['video'],'video fingerprint mismatch')
    ids=[129662,129787,129825,129872,129976,130081,130195,130308,130337]
    hits=sorted(int(i) for i,v in manifest['selected'].items() if 2105000<=v<=2363000)
    must(hits==ids,'frame selection')
    for num in ids:
        t=manifest['selected'][str(num)]
        h=hashlib.sha256(z.read(f'frames/f{num:08}.png')).hexdigest()
        must(h==manifest['frame_hashes'][str(num)],'image')
        cue=[i for i,(_,a,b,_) in raw['records'].items() if a<=t<b]
        print('PNG',num,t,'SRT',cue or 'gap',h)
    must(not any(3146000<=v<=3269000 for v in manifest['selected'].values()),'revisit screen')
    print('Selected frames only. No full recording verification.')
old=[w for n in (65,66,67) for w in read(here.parent/f'school{n}/cue_index.json')['windows_ms']]
def span(ws):
    end=total=0
    for a,b in sorted(ws):
        total+=max(0,b-max(end,a))
        end=max(end,b)
    return total
delta=span(old+raw['windows_ms']+[[3146000,3269000]])-span(old)
must(delta==148000,'overlap')
print('new ms across this series',delta,'unique ms in 65-67 and 69',span(old)+delta)
print('no pupil run, no grade')

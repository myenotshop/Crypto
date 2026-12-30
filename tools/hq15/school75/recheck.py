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
    must(len(samples)==58,'sample count')
    for t,n in samples:
        name=f'frames/f{int(n):08}.png'
        must(z.namelist().count(name)==1 and hashlib.sha256(z.read(name)).hexdigest()==index['frame_hashes'][n],name)
        print(n,t,[k for k,(ix,a,b,heard) in c['records'].items() if a<=t<b])
print('addressed',c['addressed'],'next',c['next_unmapped'],'remaining outside old map',c['outside_not_yet_routed'])

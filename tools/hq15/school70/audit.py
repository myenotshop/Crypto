from checklist import *
import subprocess,zipfile
def update():
    old=here.parent/'school69'
    for name in ['written.tsv','evidence.md','reading.md','checklist.py']:
        must(hashfile(here/name)==hashfile(old/name),name)
    claims=read(old/'receipts.json')
    allowed={f'02.1.{i:02}/C' for i in range(1,40,2)}|{f'02.2.{i:02}/S' for i in [4,8,11,13,14]}
    f=here/'review.md'
    for j,line in enumerate(f.read_text().splitlines(),1):
        if ' | подтверждено | ' not in line:continue
        k,r,_,body=line.split(' | ')
        must(k in allowed and claims[k] is None and body.strip(),'target '+k)
        allowed.remove(k)
        claims[k]=dict(file=f.name,reviewer=r,line=j,sha256=hashfile(f))
    must(not allowed,'missing')
    return claims
if __name__=='__main__':
    source,flac,pack=map(Path,sys.argv[1:])
    must(update()==read(here/'receipts.json'),'receipts')
    must(check(source,'check')==2,'admission')
    raw=read(here/'cue_index.json')
    must(subprocess.check_output([sys.executable,'-B',here/'trace_source.py',source,flac],text=True)==(here/'cue_index.json').read_text(),'index')
    with zipfile.ZipFile(pack) as z:
        m=json.loads(z.read('index.json'))
        must(m['video']==read(here.parent/'school53/verified.json')['video'],'video')
        selected=sorted((ts,int(k)) for k,ts in m['selected'].items() if 2365000<=ts<2884000)
        must(len(selected)==27,'selection')
        for ts,n in selected:
            h=hashlib.sha256(z.read(f'frames/f{n:08}.png')).hexdigest()
            must(h==m['frame_hashes'][str(n)],'frame')
            ids=[k for k,(_,a,b,_) in raw['records'].items() if a<=ts<b]
            print('png',n,ts,'cue',ids or 'gap',h)
    print('review intervals',raw['windows_ms'],'cues',raw['addressed'],'outside remaining',raw['outside_not_yet_routed'])
    print('no automatic promotion')

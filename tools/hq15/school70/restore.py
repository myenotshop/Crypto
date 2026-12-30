"""Trial recovery in an empty temporary folder. No video processing or outbound access."""
import hashlib,json,shutil,sys,tempfile,zipfile,subprocess
from pathlib import Path
from checklist import must, read, hashfile, here, unique
pack_hash='cf1f48b1a9fbec6b03601d3e4e7c42e9afc2133eddf656fc45a2e3e4ffe89e82'
def fileset(names,want):
    must(len(set(names))==len(names),'duplicate')
    must(not (set(names)-want),'foreign')
    must(not (want-set(names)),'missing')
def run(root,images,pack):
    base=here.parent/'school61'
    older=read(here.parent/'school53/verified.json')
    sources=read(base/'evidence.json')['sources']
    must(hashfile(pack)==pack_hash,'archive changed')
    with tempfile.TemporaryDirectory() as t,zipfile.ZipFile(pack) as z:
        out=Path(t)
        def copy(p,name):
            to=out/name
            to.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p,to)
            return to
        for name,h in sources.items():
            if name.endswith(('.srt','.md')):
                must(hashfile(copy(root/name,name))==h,'source')
        original='учебная-база/оригиналы.json'
        copy(root/original,original)
        for file,oid,cap in read(base/'illustrations.json'):
            copy(images/file,'учебная-база/img/'+file)
        subprocess.run([sys.executable,'-B',base/'verify_sources.py',out],check=True)
        index=json.loads(z.read('index.json'),object_pairs_hook=unique)
        must(index['video']==older['video'],'video identifier')
        expected={'audio.flac':older['audio'],'index.json':'bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'}
        for n in index['selected']:
            expected[f'frames/f{int(n):08}.png']=index['frame_hashes'][n]
        must(len(expected)==400,'size')
        names=z.namelist()
        fileset(names,set(expected))
        for reason,changed in [('missing',names[:-1]),('duplicate',names+names[:1]),('foreign',names+['unlisted.png'])]:
            try: fileset(changed,set(expected))
            except ValueError as e:
                must(str(e)==reason,'wrong failure')
                print('rejected',reason)
            else: raise ValueError('missed '+reason)
        for name,h in expected.items():
            f=out/name
            f.parent.mkdir(exist_ok=True)
            with z.open(name) as r,f.open('wb') as w:shutil.copyfileobj(r,w)
            must(hashfile(f)==h,'corrupt '+name)
        print('restored 7 lessons, 10 illustrations, SRT, FLAC, index and 398 selected PNG')
        print('no independent full inventory or parts 01-08 verified. Intake remains open.')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))

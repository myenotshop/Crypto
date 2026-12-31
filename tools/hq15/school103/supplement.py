"""Private temporary recovery test for the teaching supplement only. No network or media exports."""
from base64 import b64decode
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse,csv,io,json,re,subprocess,sys
from PIL import Image
from channels import native
from source_clock import ROOT,require,sha

ZERO='cf1f48b1a9fbec6b03601d3e4e7c42e9afc2133eddf656fc45a2e3e4ffe89e82'
PACK='6b91513e0af9cfc1fbc98c5873e39c2d6a565ae27eee36a6cf80113d816317e5'
HTML='1cf3b248f0c3f681c6303d8795f5f4c08332b2592e39a1c69dca7ca7fb83aff3'
INDEX='bd6f9f0461fc5de9aa96a215aa5764fd8485e8e1fbedaadff69cc3163adf99ca'
FIXED={'index.json':'671b9772ceb2d588ae04abb287d956a439bbeedc27722893d32d4ad605554910',
       'notes/A.json':'f1e6e55957a050e149108d7514d3accccd1c1f18723a558a3517db1d04432031',
       'notes/B.json':'24b0b51e821345e7a8146b591d15f13c942c7881ee58f4425c0c25a4d01fc338'}
def checked(buf,key):
    require(sha(buf)==key,'bytes')
    return buf

def table(name,key):
    data=checked((ROOT/name).read_bytes(),key)
    return list(csv.reader(data.decode().splitlines(),delimiter='\t'))[1:]

def png(n):return 'frames/f%08d.png'%int(n)
def audio(k):return 'audio/srt-'+str(k)+'.flac'

def catalog(z):
    raw=checked(z.read('index.json'),INDEX)
    stamps=table('../school81/frames.tsv','bf686e063a958f0addd702490e731e05fa3d0eb438a2e7520bf0626053131763')
    clips=table('clip-audio.tsv','27887628d7b213da782b536ded5053632eb088fe1dcc089422a99396e1084e6c')
    idx=json.loads(raw)
    full=dict(FIXED)
    meta={}
    for k,t,source,cue in stamps:
        if 'E' in source:
            full[png(k)]=idx['frame_hashes'][k]
            meta[png(k)]=(t,t,cue)
    for k,a,b,_,first,last,cut,digest,*rest in clips:
        full[audio(k)]=digest
        meta[audio(k)]=(a,b,first+'–'+last)
    require(len(full)==230 and len(set(full.values()))==230,'manifest')
    return full,meta,[png(k) for k in idx['selected'] if png(k) in full],list(map(int,idx['frame_hashes']))

def exact(names,expected):
    require(len(names)==len(set(names)) and set(names)==set(expected),'names')

def write(root,name,buf,digest):
    checked(buf,digest)
    p=root/name
    p.parent.mkdir(exist_ok=True)
    with p.open('xb') as f:f.write(buf)

def fallback(z,html,root,full,common):
    byhash={v:k for k,v in full.items()}
    origins={}
    for key in common:
        write(root,key,z.read(key),full[key])
        origins[key]='00'
    for fmt,blob in re.findall(rb'data:(audio/flac|image/png);base64,([^"]+)"',checked(html,HTML)):
        b=b64decode(blob,validate=True)
        k=byhash[sha(b)]
        require(k.endswith('.png' if fmt==b'image/png' else '.flac'),'format')
        if k in origins:
            require(origins[k]=='00' and (root/k).read_bytes()==b,'conflict')
            origins[k]='00+HTML'
        else:
            write(root,k,b,full[k])
            origins[k]='HTML'
    require(Counter(origins.values())=={'00':9,'00+HTML':2,'HTML':17},'overlap')
    return origins

def inventory(root,want):
    paths=list(root.rglob('*'))
    require(not any(p.is_symlink() for p in paths),'link')
    exact([p.relative_to(root).as_posix() for p in paths if p.is_file()],want)
    for name,digest in want.items():checked((root/name).read_bytes(),digest)

def inspect(root,zero):
    # New interpreter. Neither the E zip nor the HTML path is supplied.
    with ZipFile(zero) as z:full,meta,_,ids=catalog(z)
    inventory(root,full)
    idx=json.loads((root/'index.json').read_bytes())
    require({png(k):str(t) for k,t in idx['selected_ms'].items()}==
            {k:v[0] for k,v in meta.items() if k.endswith('.png')},'clock')
    total=0
    for name,(a,b,_) in meta.items():
        if name.endswith('.png'):
            with Image.open(root/name) as im:
                im.load()
                require((im.format,im.mode,im.size)==('PNG','RGB',(2560,1376)),'PNG')
        else:
            x=native((root/name).read_bytes())
            require(x.shape==((int(b)-int(a))*48,2),'stereo samples')
            total+=len(x)
    for side,count in [('A',754),('B',753)]:
        log=json.loads((root/'notes'/(side+'.json')).read_bytes())
        calls={r['label']:r['images'] for r in log}
        require(len(calls)==len(log)==count and all(r['side']==side for r in log),'journal')
        parts=[calls['part-'+str(i)] for i in range(378)]
        require([n for p in parts for n in p]==ids and len(ids)==16673,'order')
        require(all(set(calls.get('zoom-'+str(i),[]))<=set(p) for i,p in enumerate(parts)),'zoom')
    print('E restored, 230 files, 192 PNG, 35 stereo FLAC,',total,'sample pairs, 754+753 entries')

def february(root,meta):
    import numpy as np
    def picture(n):
        return np.asarray(Image.open(root/png(n)).convert('RGB'))
    expected=[(258,351,528),(351,496,607),(474,496,549),(474,547,558)]
    im=picture(260623)[:,:,0]
    for x,(a,b,c) in zip([1194,1205,1216,1228],expected):
        both=(im[225:645,x-4]<125)&(im[225:645,x+4]<125)
        hits=np.flatnonzero(both[:-1]&both[1:])+225
        require(hits.tolist()==list(range(a,b)),'body')
        require((im[b:c+1,x]<125).all() and im[c+1,x]>195,'wick')
    for n in (260623,264046,264077,264094):
        p=picture(n).astype(int)
        for x,y,d in [(1194,310,152),(1205,380,152),(1216,483,225),(1228,510,152)]:
            require(abs(int(p[y,x-2,0])-d)<7,'candle color')
        edge=p[335:515,1209,0]<130
        require((np.flatnonzero(edge[1:]&edge[:-1])+335).tolist()==([] if n==260623 else [346])+list(range(351,496)),'second edge')
        for limit in (29,47,65):
            r,g,b=p[335:580,1178:1300].transpose(2,0,1)
            y,x=np.nonzero((r-g>limit)&(r-b>limit-10))
            y+=335
            rows=[y[(lo<=y)&(y<hi)] for lo,hi in [(340,357),(458,496),(544,568)]]
            count={260623:0,264046:2,264077:3,264094:3}[n]
            require(sum(map(len,rows))==len(y) and all((len(v)>0)==(j<count) for j,v in enumerate(rows)),'strokes')
            if count:
                require(344<=min(rows[0])<=max(rows[0])<=349 and 466<=min(rows[1])<=max(rows[1])<=477,'bands')
            if count==3:require(553<=min(rows[2])<=max(rows[2])<=558,'third')
    require([int(meta[png(n)][0]) for n in (264046,264077,264094)]==[4400767,4401283,4401567],'clock')
    for side,n in [('A',264077),('B',264071)]:
        j=json.loads((root/'notes'/(side+'.json')).read_bytes())
        z,=[v for v in j if v['label']=='zoom-238']
        require(n in z['images'] and str(n) in z['reply']['observations'],'zoom reference')
    require(png(264071) not in meta,'another source available')
    print('third stroke bounded by two PNG 516 ms apart, second stroke outside second close')

def reject(f,why,*args):
    try:f(*args)
    except ValueError as ex:
        require(str(ex)==why,'wrong error')
        return
    raise AssertionError('accepted corruption')

def trial(zero,evidence,html,generate):
    with TemporaryDirectory(prefix='enot-E-') as temp:
        root=Path(temp)
        restored=root/'E'
        spare=root/'copy'
        restored.mkdir()
        spare.mkdir()
        with ZipFile(io.BytesIO(checked(zero.read_bytes(),ZERO))) as z:
            full,meta,common,_=catalog(z)
            origins=fallback(z,html.read_bytes(),spare,full,common)
        subset={k:full[k] for k in origins}
        inventory(spare,subset)
        reject(inventory,'names',spare,full)
        with ZipFile(io.BytesIO(checked(evidence.read_bytes(),PACK))) as archive:
            exact(archive.namelist(),full)
            for k,v in full.items():write(restored,k,archive.read(k),v)
        subprocess.run([sys.executable,'-B',__file__,'--inspect',str(restored),str(zero)],check=True)
        for k in origins:require((spare/k).read_bytes()==(restored/k).read_bytes(),'compare')
        reject(exact,'names',list(full)+['notes/A.json'],full)
        reject(exact,'names',list(full)+['unexpected'],full)
        february(restored,meta)
        p=restored/png(260623)
        p.unlink()
        reject(inventory,'names',restored,full)
        q=restored/png(260796)
        p.write_bytes(q.read_bytes())
        reject(inventory,'bytes',restored,full)
        b=q.read_bytes()
        # Restore the missing entry before isolating a single-bit change.
        with ZipFile(evidence) as source:p.write_bytes(checked(source.read(png(260623)),full[png(260623)]))
        q.write_bytes(b[:-1]+bytes([b[-1]^1]))
        reject(inventory,'bytes',restored,full)
        rows=['file\tstart_ms\tend_ms_or_point\tcue_or_complete_range\tother_identical_bytes']
        for k in sorted(full):
            rows.append('\t'.join([k,*meta.get(k,('-','-','-')),origins.get(k,'-')]))
        result=('\n'.join(rows)+'\n').encode()
    require(not root.exists(),'cleanup')
    dest=ROOT/'supplement.tsv'
    if generate:dest.write_bytes(result)
    require(dest.read_bytes()==result,'report')
    print('00 + HTML:',len(origins),'identical files,',len(full)-len(origins),'not recovered, 6 mutations rejected')

if __name__=='__main__':
    if sys.argv[1:2]==['--inspect']:
        inspect(*map(Path,sys.argv[2:]))
    else:
        ap=argparse.ArgumentParser()
        for k in ['zero','evidence','html']:ap.add_argument(k,type=Path)
        ap.add_argument('--tables',action='store_true')
        args=ap.parse_args()
        trial(args.zero,args.evidence,args.html,args.tables)

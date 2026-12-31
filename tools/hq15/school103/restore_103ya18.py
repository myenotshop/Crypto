"""Л1. Копии двух комплектов Windows и сравнение с PNG 00/E. Только временные файлы."""
from pathlib import Path
from tempfile import TemporaryDirectory
from fractions import Fraction as F
from zipfile import ZipFile
from subprocess import check_output, run
import hashlib, io, json, sys
import numpy as np
from PIL import Image
from cut_check import records
from hearing_103ya10 import check, sha, material

SRC = '01d17cd1b82328fad1473c151c332d95883a03cdb645a5ead19b42fc5ab02581'
ZIP = ['1a6bd5f83c604e3df507aa1f1ccfefab690f0a15b14116c658cd7f900dcef10e',
       '7a9ce2eb9bb455fdb528e2d113eb325b511144200f909411ff00b5233ca3d618']
REPORT = ['7dacde00520c6b54480fdeaae1a63ef75d23873f7eb7244ae8ee7966a3050842',
          'b8376db5a12e92ae7359c6f1f5fa34832f1ddd352da6ed50bce4dd452d9a18e5']


def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):
            h.update(b)
    return h.hexdigest()


def manifest(raw, k):
    check(sha(raw)==REPORT[k], 'report')
    d = json.loads(raw)
    rows = d['files'] if k else d['cache']['png']
    out = {'report.json': (len(raw),REPORT[k])}
    for i,r in enumerate(rows,1):
        name = (f"clip-{i:02}-{r['start_ms']}-{r['end_ms_exclusive']}.mkv" if k
                else f"cache/f{r['frame']:08}.png")
        check(name==r['file'] and name not in out,'address')
        out[name] = (r['size' if k else 'bytes'],r['sha256'])
    check(len(out)==10+2*k,'number')
    return d,out


def restore(src, root, k):
    check(digest(src)==ZIP[k],'Windows archive')
    with ZipFile(src) as z:
        d,files=manifest(z.read('report.json'),k)
        check(sorted(z.namelist())==sorted(files),'members')
        for name in files:
            dest=root/name
            dest.parent.mkdir(exist_ok=True,parents=True)
            with dest.open('xb') as fd:
                fd.write(z.read(name))


def verify(root, k):
    d,files=manifest((root/'report.json').read_bytes(),k)
    check(sorted(p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file())==sorted(files),'roster')
    for name,(size,h) in files.items():
        p=root/name
        check(p.stat().st_size==size and digest(p)==h,'content')
    return d,files


def fault_test(root,k):
    _,files=verify(root,k)
    out=root.parent/'hold'
    for name in files:
        p=root/name
        p.rename(out)
        try:
            for mode in ('missing','substitution'):
                if mode=='substitution':
                    data=bytearray(out.read_bytes())
                    data[len(data)//2]^=1
                    p.write_bytes(data)
                try:
                    verify(root,k)
                except (ValueError,FileNotFoundError) as err:
                    if name!='report.json':
                        check(str(err)==('roster' if mode=='missing' else 'content'),'unexpected failure')
                else:
                    raise ValueError('accepted faulty copy')
        finally:
            out.replace(p)
    verify(root,k)


def clocks(a,b,source,times):
    s=a['source']
    check(s['sha256']==source==b['source_sha256']==SRC and
          s['bytes']==b['source_bytes']==3575148072,'source')
    check(s['parts']==s['status']=='MATCH','parts')
    parts=s['part_manifest']
    check([r['part'] for r in parts]==list(range(1,9)) and sum(r['bytes'] for r in parts)==s['bytes'],'manifest')
    v,u=a['tracks']['streams']
    form=a['tracks']['format']
    check(all(F(x['start_time'])==0 for x in [v,u,form]),'start')
    check(F(v['avg_frame_rate'])==60 and v['duration']==form['duration'],'rate')
    rate=int(u['sample_rate'])
    check(rate==48000 and u['channels']==2,'channels')
    # Only possible integral counts if durations are rounded to six decimals.
    def unique(seconds, rate):
        count=round(seconds*rate)
        check(abs(seconds-F(count,rate))<=F(1,2000000)<F(1,2*rate),'rounding')
        return count
    video, sound=F(v['duration']),F(u['duration'])
    frames=unique(video,60)
    samples=unique(sound,rate)
    check((frames,samples)==(411614,329289728),'duration')
    check(max(times)==frames-1 and times[frames-1]==round(video*1000),'last index')
    check(round(F(samples,3))==109763243 and 3*109763243-samples==1,'FLAC')
    check(1000*(F(times[frames-1],1000)-F(109763243,16000))==F(485,16),'difference')
    check(sorted((r['from_ms'],r['end_ms_exclusive']) for r in a['media'] if r['end_ms_exclusive'])
          ==[(r['start_ms'],r['end_ms_exclusive']) for r in b['files']],'windows')


def pins(root,report,saved,times):
    items={}
    for item in report['cache']['png']:
        n=item['frame']
        check(n not in saved and times[n]==item['ms'],'Windows stamp')
        items[n]=(root/item['file']).read_bytes()
        saved[n]=(times[n],'W')
    return items


def match(ref,frames,mid):
    # On changing pixels use only the available decoded images to define the mask.
    # Return mean absolute errors for full image and changing pixels separately.
    mask=np.ptp(frames,axis=0)>=24
    full=[np.abs(f-ref).mean() for f in frames]
    dif=[np.abs(f[mask]-ref[mask]).mean() if mask.any() else -1 for f in frames]
    # Can a neighbour be distinguished from the closest frame at the same contrast?
    peaks=[int(np.max(np.abs(f.astype('int16')-frames[mid]))) for f in frames]
    return int(mask.sum()),full,dif,peaks


def frames_for(path,seq):
    expr='+'.join('eq(n\\,%d)'%i for i in seq)
    raw=check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','3',
        '-protocol_whitelist','file','-i',str(path),'-an','-filter_threads','1','-vf',
        'select='+expr+',extractplanes=y','-fps_mode','passthrough',
        '-pix_fmt','gray','-f','rawvideo','-'])
    return np.frombuffer(raw,dtype='u1').reshape(len(seq),1376,2560)


def scan(root,z,e):
    _,_,_,_,times,_,saved,hashes=records(z,e)
    (w,a),(v,b)=[(root/str(i),verify(root/str(i),i)[0]) for i in range(2)]
    clocks(a,b,json.loads(z.read('index.json'))['video'],times)
    items=pins(w,a,saved,times)
    print('файл\tбайт\tSHA256')
    for k in (0,1):
        for name,(size,h) in verify(root/str(k),k)[1].items():
            print(str(k+1)+'/'+name,size,h,sep='\t')
    print('клип\tPNG\tисточник\tмс_PNG\tближайший_кадр_с_нуля\tмс_кадра\tразность_мс\tот_кадра\tменялось_пикселей\tошибки_весь_кадр\tошибки_изменения\tпик_разности_с_ближайшим')
    count=0
    for k,r in enumerate(b['files'],1):
        x,y=r['start_ms'],r['end_ms_exclusive']
        refs=[n for n in sorted(saved) if x<=times[n]<y]
        if not refs: continue
        path=v/r['file']
        pts=sorted(map(int,check_output(['ffprobe','-v','error','-protocol_whitelist','file',
            '-select_streams','v','-show_entries','packet=pts','-of','csv=p=0',str(path)]).splitlines()))
        check(len(pts)==r['check']['frames'] and set(np.diff(pts))<={16,17},'PTS')
        seqs={}
        for n in refs:
            idx=min(range(len(pts)),key=lambda i:abs(x+pts[i]-times[n]))
            seqs[n]=(idx,list(range(max(0,idx-2),min(len(pts),idx+3))))
        seq=sorted({i for _,nums in seqs.values() for i in nums})
        imgs=frames_for(path,seq)
        for n,(idx,nums) in seqs.items():
            origin=saved[n][1]
            if n in items:
                raw=items[n]
            else:
                raw=(z if '0' in origin else e).read(f'frames/f{n:08}.png')
            check(sha(raw)==hashes[str(n)],'PNG')
            with Image.open(io.BytesIO(raw)) as im:
                check(im.size==(2560,1376),'dimension')
                rgb=np.asarray(im.convert('RGB'),dtype=np.float32)
            ref=(16+(rgb[:,:,0]*.2126+rgb[:,:,1]*.7152+rgb[:,:,2]*.0722)*(219/255))
            j,full,dif,peaks=match(ref,imgs[[seq.index(i) for i in nums]],nums.index(idx))
            fmt=lambda a:','.join(f'{x:.5f}' for x in a)
            print(k,n,origin,times[n],idx,x+pts[idx],x+pts[idx]-times[n],nums[0],j,fmt(full),fmt(dif),",".join(map(str,peaks)),sep='\t')
            count+=1
    check(count==26,'anchors')


if __name__=='__main__':
    if sys.argv[1]=='--reopen':
        with ZipFile(sys.argv[3]) as z, ZipFile(sys.argv[4]) as e:
            scan(Path(sys.argv[2]),z,e)
    else:
        review,clips,zero,extra=map(Path,sys.argv[1:])
        material(zero)
        with TemporaryDirectory() as t:
            root=Path(t)
            for k,src in enumerate([review,clips]):
                restore(src,root/str(k),k)
                fault_test(root/str(k),k)
            run([sys.executable,'-B',__file__,'--reopen',t,str(zero),str(extra)],check=True)
